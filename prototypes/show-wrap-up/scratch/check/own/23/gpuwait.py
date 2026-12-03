import subprocess, time
for i in range(60):
    u = int(subprocess.run(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],capture_output=True,text=True).stdout.split()[0])
    if u <= 16000: print("ok", u); break
    print("busy", u, flush=True); time.sleep(60)
