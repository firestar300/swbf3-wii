import re,subprocess,time,sys
T=0x91c8ea10; N=0xa7
def drv(s): subprocess.run(['python','drive.py',s],capture_output=True)
def lines(): return [l for l in open('snaps/ctl2.log') if re.search(rf' peek {T:x} [0-9a-f]',l)]
def peek():
    n0=len(lines()); drv(f'peek_{T:x}_{N*0x38:x}')
    for _ in range(50):
        if len(lines())>n0: break
        time.sleep(0.2)
    L=lines()[-1].split()
    b=bytes.fromhex(L[3]); return {b[i*0x38:i*0x38+0x20].split(b'\0')[0].decode('latin1'): b[i*0x38+0x30] for i in range(N)}
base=peek()
for arg in sys.argv[1:]:
    nm,m=arg.split('=')
    m=m if '_' in m else m+'_0_0_0_0'
    drv(f'cl_{m}; wait 2'); v=peek(); drv('cl_0_0_0_0_0; wait 2.5')
    print(nm, sorted(k for k in v if v[k]!=base[k] and not k.startswith(('tilt','nunTilt','gForce','pointer','aimRet','stick'))),flush=True)
