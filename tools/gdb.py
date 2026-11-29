import socket, struct, time
class Gdb:
    def __init__(s, port=2345, host='127.0.0.1'):
        for i in range(60):
            try: s.s=socket.create_connection((host,port)); break
            except OSError: time.sleep(1)
        s.s.settimeout(None); s.buf=b''
    def _rd(s,n=1):
        while len(s.buf)<n:
            c=s.s.recv(65536)
            if not c: raise EOFError
            s.buf+=c
        r=s.buf[:n]; s.buf=s.buf[n:]; return r
    def recv(s, timeout=None):
        s.s.settimeout(timeout)
        try:
            while True:
                c=s._rd()
                if c==b'$': break
        finally: s.s.settimeout(None)
        data=b''
        while True:
            c=s._rd()
            if c==b'#': break
            data+=c
        s._rd(2); s.s.sendall(b'+'); return data.decode()
    def send(s,cmd):
        cs=sum(cmd.encode())&0xff
        s.s.sendall(f'${cmd}#{cs:02x}'.encode())
    def cmd(s,c):
        s.send(c); return s.recv()
    def regs(s):
        r=s.cmd('g'); b=bytes.fromhex(r)
        g=list(struct.unpack('>32I',b[:128]))
        rest=b[128+256:]
        n=len(rest)//4; ex=list(struct.unpack('>%dI'%n,rest[:n*4]))
        return g,ex,r
    def mem(s,a,n):
        out=b''
        while n:
            k=min(n,0x800); r=s.cmd(f'm{a:x},{k:x}')
            if len(r)!=2*k : raise IOError(r)
            out+=bytes.fromhex(r); a+=k; n-=k
        return out
    def u32(s,a): return struct.unpack('>I',s.mem(a,4))[0]
