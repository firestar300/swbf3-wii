import sys, time, os, subprocess
D=r'D:/Dolphin-x64/debug_tools/snaps'
for step in ' '.join(sys.argv[1:]).split(';'):
    a=step.split()
    if not a: continue
    if a[0]=='wait': time.sleep(float(a[1])); continue
    if a[0]=='shot':
        subprocess.run(['powershell','-ExecutionPolicy','Bypass','-File',r'D:\Dolphin-x64\debug_tools\capture.ps1',os.path.join(os.environ['TEMP'],'bf3',a[1]+'.png')],capture_output=True); continue
    name='_'.join(a); open(os.path.join(D,name),'w').close()
    while os.path.exists(os.path.join(D,name)): time.sleep(0.2)
    time.sleep(0.3)
print('done')
