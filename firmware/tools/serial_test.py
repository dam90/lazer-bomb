# Bench test on a real board. Usage: python tools/serial_test.py PORT
import serial,time,sys
s=serial.Serial(); s.port=sys.argv[1]; s.baudrate=115200; s.timeout=0.05
s.dtr=False; s.rts=False; s.open()
t0=time.time()
def rd(sec,until=None):
    end=time.time()+sec; b=''
    while time.time()<end:
        x=s.read(200).decode('latin1')
        if x: b+=x
        if until and until in b: break
    print(b,end='',flush=True); return b
s.rts=True; time.sleep(.1); s.rts=False
out=rd(5,'delay=4s'); assert 'grenade ready' in out and 'team=ALL' in out
def k(c,want):
    s.write(c.encode()); b=rd(1.0,want); assert want in b,(c,want)
for c,t in zip('bgwr',('BLUE','GREEN','WHITE','RED')): k(c,'team='+t)
k('2','delay=2s')
k('a','state=ARMED'); k('b','ignored')
rd(4,'BOOM team=RED'); rd(1); k('c','state=SAFE')          # stop a spray early
assert 'BOOM' not in rd(1)
k('a','state=ARMED'); k('c','state=SAFE'); assert 'BOOM' not in rd(3)
k('x','team=ALL'); k('a','state=ARMED')
assert 'BOOM team=ALL' in rd(4,'team=ALL\r\n'); st=time.time()
b=rd(12,'frames='); el=time.time()-st; b+=rd(.3)
n=int(b.split('frames=')[1].split()[0]); print(f'[sprayed {n} frames in {el:.2f}s]')
assert 9.8<el<10.4 and n>140
k('a','ignored'); time.sleep(3.2); k('?','state=SAFE')
print('SERIAL TEST PASSED')
