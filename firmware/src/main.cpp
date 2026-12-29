// Laser tag grenade. See ../README.md for the circuit and the IR protocol.
//
// Build flags select the hardware (see platformio.ini):
//   PIN_IR, PIN_ARM_BUTTON             always needed
//   PIN_STATUS_LED                     plain LED, optional
//   PIN_RGB, RGB_COUNT                 WS2812B lights, optional
//   PIN_I2S_BCLK, _LRC, _DIN           MAX98357A amplifier and speaker, optional
//   PIN_DELAY_POT                      delay knob, optional
//   CONSOLE_USB_JTAG                   serial over the chip's own USB port
#include <stdio.h>

#include <atomic>

#include "driver/gpio.h"
#ifdef PIN_I2S_BCLK
#include "driver/i2s_std.h"
#endif
#include "driver/rmt_encoder.h"
#include "driver/rmt_tx.h"
#ifdef PIN_RGB
#include "driver/spi_master.h"
#endif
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
#include "effects.h"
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

// What the light and sound tasks need to know. The main loop writes, they read.
std::atomic<grenade::State> fx_state{grenade::State::SAFE};
std::atomic<uint32_t> fx_since{0}, fx_delay{0}, fx_changes{0};

void announce_state() {
  static grenade::State last = grenade::State::SAFE;
  if (fsm.state() == last) return;
  last = fsm.state();
  fx_delay = fsm.delay_ms();
  fx_since = now_ms();
  fx_state = last;
  fx_changes++;
}

#ifdef PIN_RGB
// The lights use SPI because it feeds them by DMA: no interrupt has to arrive on time.
void light_task(void *) {
  static WORD_ALIGNED_ATTR DMA_ATTR uint8_t data[RGB_COUNT * 9 + 90];  // zeros at the end latch the colours
  spi_bus_config_t bus = {};
  bus.mosi_io_num = PIN_RGB;
  bus.miso_io_num = bus.sclk_io_num = bus.quadwp_io_num = bus.quadhd_io_num = -1;
  bus.max_transfer_sz = sizeof(data);
  ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));
  spi_device_interface_config_t dev = {};
  dev.clock_speed_hz = 2500000;
  dev.spics_io_num = -1;
  dev.queue_size = 1;
  spi_device_handle_t spi;
  ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &spi));

  effects::Rgb px[RGB_COUNT];
  while (true) {
    effects::render(fx_state, now_ms() - fx_since, fx_delay, px, RGB_COUNT);
    effects::ws2812_spi(px, RGB_COUNT, data);
    spi_transaction_t tx = {};
    tx.length = sizeof(data) * 8;
    tx.tx_buffer = data;
    ESP_ERROR_CHECK(spi_device_transmit(spi, &tx));
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}
#endif

#ifdef PIN_I2S_BCLK
void sound_task(void *) {
  constexpr int BLOCK = 160;  // 10 ms
  i2s_chan_handle_t out;
  i2s_chan_config_t chan = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
  chan.dma_desc_num = 4;
  chan.dma_frame_num = BLOCK;
  chan.auto_clear = true;
  ESP_ERROR_CHECK(i2s_new_channel(&chan, &out, nullptr));
  i2s_std_config_t cfg = {};
  cfg.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(effects::SAMPLE_RATE);
  cfg.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
  cfg.gpio_cfg.mclk = I2S_GPIO_UNUSED;
  cfg.gpio_cfg.bclk = static_cast<gpio_num_t>(PIN_I2S_BCLK);
  cfg.gpio_cfg.ws = static_cast<gpio_num_t>(PIN_I2S_LRC);
  cfg.gpio_cfg.dout = static_cast<gpio_num_t>(PIN_I2S_DIN);
  cfg.gpio_cfg.din = I2S_GPIO_UNUSED;
  ESP_ERROR_CHECK(i2s_channel_init_std_mode(out, &cfg));
  ESP_ERROR_CHECK(i2s_channel_enable(out));

  static effects::Synth synth;
  uint32_t seen = fx_changes;
  synth.enter(grenade::State::SAFE, 0);
  while (true) {
    if (fx_changes != seen) {
      seen = fx_changes;
      synth.enter(fx_state, fx_delay);
    }
    int16_t pcm[BLOCK * 2];
    for (int i = 0; i < BLOCK; i++) {
      pcm[i * 2] = pcm[i * 2 + 1] = static_cast<int16_t>(synth.next() * VOLUME_PERCENT * 327);
    }
    size_t n;
    ESP_ERROR_CHECK(i2s_channel_write(out, pcm, sizeof(pcm), &n, portMAX_DELAY));  // waits for room
  }
}
#endif

// The plain LED shows warnings only, so it stays off while safe.
void warning_led(bool on) {
#ifdef PIN_STATUS_LED
  gpio_set_level(static_cast<gpio_num_t>(PIN_STATUS_LED), on);
#else
  (void)on;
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
  warning_led(n % 2 == 0);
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

void update_warning_led() {
  uint32_t t = now_ms(), left = fsm.remaining_ms(t);
  uint32_t period = left > 2000 ? 500 : left > 1000 ? 250 : 100;
  warning_led(fsm.state() == grenade::State::ARMED && t % period < period / 2);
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

#ifdef PIN_RGB
  xTaskCreate(light_task, "light", 4096, nullptr, 2, nullptr);
#endif
#ifdef PIN_I2S_BCLK
  xTaskCreate(sound_task, "sound", 4096, nullptr, 5, nullptr);
#endif

  bool was_spraying = false;
  int frames = 0;
  while (true) {
    for (int c; (c = read_key()) >= 0;) handle_key(static_cast<char>(c));
    poll_button();
    fsm.tick(now_ms());
    announce_state();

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
      update_warning_led();
      vTaskDelay(pdMS_TO_TICKS(10));
    }
  }
}
