// Laser tag grenade. See ../README.md for the circuit and the IR protocol.
//
// Build flags select the hardware (see platformio.ini):
//   PIN_IR, PIN_ARM_BUTTON             always needed
//   PIN_STATUS_LED                     plain LED, optional
//   PIN_RGB, RGB_COUNT                 WS2812B lights, optional
//   PIN_DELAY_POT                      delay knob, optional
//   CONSOLE_USB_JTAG                   serial over the chip's own USB port
#include <stdio.h>

#include "driver/gpio.h"
#include "driver/rmt_encoder.h"
#include "driver/rmt_tx.h"
#ifdef CONSOLE_USB_JTAG
#include "driver/usb_serial_jtag.h"
#else
#include "driver/uart.h"
#endif
#ifdef PIN_DELAY_POT
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#endif
#include "esp_err.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "grenade_fsm.h"
#include "lasertag.h"
#include "soc/soc_caps.h"

namespace {

constexpr gpio_num_t IR = static_cast<gpio_num_t>(PIN_IR);
constexpr gpio_num_t BUTTON = static_cast<gpio_num_t>(PIN_ARM_BUTTON);

constexpr uint32_t FRAME_GAP_MS = 40;
constexpr uint32_t HOLD_MS = 1000;

rmt_channel_handle_t ir_channel;
rmt_encoder_handle_t ir_encoder;
grenade::Fsm fsm;

uint32_t now_ms() { return static_cast<uint32_t>(esp_timer_get_time() / 1000); }

const char *team_name(lasertag::Team t) {
  switch (t) {
    case lasertag::BLUE: return "BLUE";
    case lasertag::RED: return "RED";
    case lasertag::GREEN: return "GREEN";
    case lasertag::WHITE: return "WHITE";
  }
  return "?";
}

struct Color { uint8_t r, g, b; };
constexpr Color OFF = {0, 0, 0}, GREEN = {0, 12, 0}, AMBER = {90, 35, 0}, WHITE = {120, 120, 120},
                BLUE = {0, 0, 20};

#ifdef PIN_RGB
rmt_channel_handle_t rgb_channel;
rmt_encoder_handle_t rgb_encoder;

void rgb_init() {
  rmt_tx_channel_config_t cfg = {};
  cfg.gpio_num = static_cast<gpio_num_t>(PIN_RGB);
  cfg.clk_src = RMT_CLK_SRC_DEFAULT;
  cfg.resolution_hz = 10000000;  // 1 tick = 0.1 us
  cfg.mem_block_symbols = SOC_RMT_MEM_WORDS_PER_CHANNEL;
  cfg.trans_queue_depth = 1;
  ESP_ERROR_CHECK(rmt_new_tx_channel(&cfg, &rgb_channel));

  rmt_bytes_encoder_config_t enc = {};
  enc.bit0.level0 = 1;
  enc.bit0.duration0 = 3;
  enc.bit0.duration1 = 9;
  enc.bit1.level0 = 1;
  enc.bit1.duration0 = 9;
  enc.bit1.duration1 = 3;
  enc.flags.msb_first = 1;
  ESP_ERROR_CHECK(rmt_new_bytes_encoder(&enc, &rgb_encoder));
  ESP_ERROR_CHECK(rmt_enable(rgb_channel));
}
#endif

// Shows one colour on whatever lights the board has. Skips repeats, which also
// leaves the WS2812B lights the idle time they need between updates.
void show(Color c) {
  static Color last = {1, 2, 3};
  if (c.r == last.r && c.g == last.g && c.b == last.b) return;
  last = c;
#ifdef PIN_STATUS_LED
  // The plain LED shows warnings only, so it stays off while safe.
  gpio_set_level(static_cast<gpio_num_t>(PIN_STATUS_LED), c.r > 0);
#endif
#ifdef PIN_RGB
  uint8_t grb[RGB_COUNT * 3];
  for (int i = 0; i < RGB_COUNT; i++) {
    grb[i * 3] = c.g;
    grb[i * 3 + 1] = c.r;
    grb[i * 3 + 2] = c.b;
  }
  rmt_transmit_config_t tx = {};
  ESP_ERROR_CHECK(rmt_transmit(rgb_channel, rgb_encoder, grb, sizeof(grb), &tx));
  ESP_ERROR_CHECK(rmt_tx_wait_all_done(rgb_channel, 50));
#endif
}

#ifdef PIN_DELAY_POT
// A 4.7k resistor above the 10k knob keeps the wiper within the ADC's range:
// 3300 mV * 10 / 14.7 = 2245 mV at the top.
constexpr int POT_FULL_MV = 2245;
adc_oneshot_unit_handle_t adc;
adc_cali_handle_t adc_cali;
adc_channel_t pot_channel;

void pot_init() {
  adc_unit_t unit;
  ESP_ERROR_CHECK(adc_oneshot_io_to_channel(PIN_DELAY_POT, &unit, &pot_channel));
  adc_oneshot_unit_init_cfg_t cfg = {};
  cfg.unit_id = unit;
  ESP_ERROR_CHECK(adc_oneshot_new_unit(&cfg, &adc));
  adc_oneshot_chan_cfg_t chan = {};
  chan.atten = ADC_ATTEN_DB_12;
  chan.bitwidth = ADC_BITWIDTH_DEFAULT;
  ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, pot_channel, &chan));
  adc_cali_curve_fitting_config_t cali = {};
  cali.unit_id = unit;
  cali.chan = pot_channel;
  cali.atten = ADC_ATTEN_DB_12;
  cali.bitwidth = ADC_BITWIDTH_DEFAULT;
  ESP_ERROR_CHECK(adc_cali_create_scheme_curve_fitting(&cali, &adc_cali));
}

uint32_t pot_delay_ms() {
  int sum = 0;
  for (int i = 0; i < 16; i++) {
    int mv = 0;
    ESP_ERROR_CHECK(adc_oneshot_get_calibrated_result(adc, adc_cali, pot_channel, &mv));
    sum += mv;
  }
  return grenade::knob_delay_ms(sum / 16, POT_FULL_MV);
}
#endif

void ir_init() {
  rmt_tx_channel_config_t cfg = {};
  cfg.gpio_num = IR;
  cfg.clk_src = RMT_CLK_SRC_DEFAULT;
  cfg.resolution_hz = 1000000;  // 1 tick = 1 us
  cfg.mem_block_symbols = SOC_RMT_MEM_WORDS_PER_CHANNEL;  // 64 or 48, by chip
  cfg.trans_queue_depth = 1;
  ESP_ERROR_CHECK(rmt_new_tx_channel(&cfg, &ir_channel));

  rmt_carrier_config_t carrier = {};
  carrier.frequency_hz = 38000;
  carrier.duty_cycle = 0.33f;
  ESP_ERROR_CHECK(rmt_apply_carrier(ir_channel, &carrier));

  rmt_copy_encoder_config_t enc = {};
  ESP_ERROR_CHECK(rmt_new_copy_encoder(&enc, &ir_encoder));
  ESP_ERROR_CHECK(rmt_enable(ir_channel));
}

void ir_send(lasertag::Team team, lasertag::Mode mode) {
  uint16_t us[lasertag::FRAME_LEN];
  lasertag::encode(team, mode, us);

  // 41 durations fill 20.5 symbols; the zero in the last half ends the frame.
  rmt_symbol_word_t sym[(lasertag::FRAME_LEN + 1) / 2] = {};
  for (size_t i = 0; i < lasertag::FRAME_LEN; i++) {
    if (i % 2 == 0) {
      sym[i / 2].level0 = 1;
      sym[i / 2].duration0 = us[i];
    } else {
      sym[i / 2].level1 = 0;
      sym[i / 2].duration1 = us[i];
    }
  }
  rmt_transmit_config_t tx = {};
  ESP_ERROR_CHECK(rmt_transmit(ir_channel, ir_encoder, sym, sizeof(sym), &tx));
  ESP_ERROR_CHECK(rmt_tx_wait_all_done(ir_channel, 200));
}

const char *target_name() { return fsm.hits_all() ? "ALL" : team_name(fsm.team()); }

// Receivers ignore their own team's code. Cycling through all four teams' codes
// hits everyone. Sending one team's codes hits everyone except that team.
void spray_frame(int n) {
  static const lasertag::Team teams[] = {lasertag::RED, lasertag::BLUE, lasertag::GREEN,
                                         lasertag::WHITE};
  show(n % 2 == 0 ? WHITE : OFF);
  ir_send(fsm.hits_all() ? teams[n % 4] : fsm.team(), lasertag::PLASMA);
}

void print_status() {
  static const char *names[] = {"SAFE", "ARMED", "SPRAYING", "COOLDOWN"};
  printf("state=%s team=%s delay=%lus\n", names[static_cast<int>(fsm.state())],
         target_name(), static_cast<unsigned long>(fsm.delay_ms() / 1000));
}

bool arm() {
#ifdef PIN_DELAY_POT
  fsm.set_delay(pot_delay_ms());  // the knob wins over a delay set by serial
#endif
  return fsm.arm(now_ms());
}

void toggle_arm() {
  if (!fsm.cancel()) arm();
  print_status();
}

int read_key() {
  uint8_t c;
#ifdef CONSOLE_USB_JTAG
  int n = usb_serial_jtag_read_bytes(&c, 1, 0);
#else
  int n = uart_read_bytes(UART_NUM_0, &c, 1, 0);
#endif
  return n == 1 ? c : -1;
}

void handle_key(char c) {
  bool ok = true;
  switch (c) {
    case 'x': ok = fsm.set_hits_all(); break;
    case 'r': ok = fsm.set_team(lasertag::RED); break;
    case 'b': ok = fsm.set_team(lasertag::BLUE); break;
    case 'g': ok = fsm.set_team(lasertag::GREEN); break;
    case 'w': ok = fsm.set_team(lasertag::WHITE); break;
    case 'a': ok = arm(); break;
    case 'c': ok = fsm.cancel(); break;
    case '?': break;
    case '\r': case '\n': return;
    default:
      if (c >= '1' && c <= '9') {
        ok = fsm.set_delay((c - '0') * 1000u);
      } else {
        printf("keys: x = hit all, r b g w = spare that team, 1-9 = delay, a = arm, c = cancel or stop, ? = status\n");
        return;
      }
  }
  if (!ok) printf("ignored in this state\n");
  print_status();
}

// Fires once per hold of the button: arms when safe, otherwise cancels or stops.
void poll_button() {
  static bool was_down = false, used = false;
  static uint32_t down_at = 0;
  bool down = gpio_get_level(BUTTON) == 0;
  if (down && !was_down) {
    down_at = now_ms();
    used = false;
  }
  if (down && !used && now_ms() - down_at >= HOLD_MS) {
    used = true;
    toggle_arm();
  }
  was_down = down;
}

void update_light() {
  uint32_t t = now_ms();
  switch (fsm.state()) {
    case grenade::State::SAFE: show(GREEN); break;
    case grenade::State::COOLDOWN: show(BLUE); break;
    case grenade::State::ARMED: {
      uint32_t left = fsm.remaining_ms(t);
      uint32_t period = left > 2000 ? 500 : left > 1000 ? 250 : 100;
      show(t % period < period / 2 ? AMBER : OFF);
      break;
    }
    case grenade::State::SPRAYING: break;  // spray_frame() flashes
  }
}

}  // namespace

extern "C" void app_main(void) {
  setvbuf(stdout, nullptr, _IONBF, 0);
  ir_init();  // first, so the IR driver is held off as early as possible
#ifdef CONSOLE_USB_JTAG
  usb_serial_jtag_driver_config_t usb = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
  ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
#else
  ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 256, 0, 0, nullptr, 0));
#endif

#ifdef PIN_STATUS_LED
  gpio_config_t out = {};
  out.pin_bit_mask = 1ULL << PIN_STATUS_LED;
  out.mode = GPIO_MODE_OUTPUT;
  ESP_ERROR_CHECK(gpio_config(&out));
#endif
#ifdef PIN_RGB
  rgb_init();
#endif
#ifdef PIN_DELAY_POT
  pot_init();
#endif

  gpio_config_t in = {};
  in.pin_bit_mask = 1ULL << BUTTON;
  in.mode = GPIO_MODE_INPUT;
  in.pull_up_en = GPIO_PULLUP_ENABLE;
  ESP_ERROR_CHECK(gpio_config(&in));

  printf("\nlaser tag grenade ready\n");
  print_status();

  bool was_spraying = false;
  int frames = 0;
  while (true) {
    for (int c; (c = read_key()) >= 0;) handle_key(static_cast<char>(c));
    poll_button();
    fsm.tick(now_ms());

    bool spraying = fsm.state() == grenade::State::SPRAYING;
    if (spraying && !was_spraying) {
      frames = 0;
      printf("BOOM team=%s\n", target_name());
    }
    if (!spraying && was_spraying) printf("spray over, frames=%d\n", frames);
    was_spraying = spraying;

    if (spraying) {
      spray_frame(frames++);
      vTaskDelay(pdMS_TO_TICKS(FRAME_GAP_MS));
    } else {
      update_light();
      vTaskDelay(pdMS_TO_TICKS(10));
    }
  }
}
