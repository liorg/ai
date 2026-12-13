עכשיו נוודא ש־PyTorch מצליח לעבוד עם CUDA
``` bash
 nvidia-smi
```

realtime 
``` bash
watch -n 1 nvidia-smi
```

לאחר מכן, היכנס ל־Terminal והרץ:


``` bash
jupyter server list
```

if empty log

``` bash
cd /workspace

jupyter lab --ip=0.0.0.0 --port=8888 --no-browser --allow-root
```

run background :
``` bash
cd /workspace

nohup jupyter lab \
  --ip=0.0.0.0 \
  --port=8888 \
  --no-browser \
  --allow-root \
  > /workspace/jupyter.log 2>&1 < /dev/null &

disown
```
log JUPITER REALTIMW
``` bash
tail -f /workspace/jupyter.log
```

``` bash

python -c "import torch; print('PyTorch:', torch.__version__); print('CUDA:', torch.version.cuda); print('Available:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0)); print('BF16:', torch.cuda.is_bf16_supported())"

```



``` bash
nvcc --version | tail -2
python -c "import torch;print('torch',torch.__version__,'cuda',torch.version.cuda,'gpu',torch.cuda.is_available())"
df -h /workspace | tail -1
nproc; free -g | head -2
git --version; cmake --version | head -1

```
פתח מחברת Python חדשה והרץ את התא הבא:
``` bash
import torch

print("PyTorch:", torch.__version__)
print("CUDA Available:", torch.cuda.is_available())
print("CUDA Version:", torch.version.cuda)

if torch.cuda.is_available():
    p = torch.cuda.get_device_properties(0)
    free, total = torch.cuda.mem_get_info()

    print("GPU:", p.name)
    print("VRAM Total:", round(total / 1024**3, 2), "GiB")
    print("VRAM Free:", round(free / 1024**3, 2), "GiB")
    print("Compute Capability:", torch.cuda.get_device_capability())
    print("BF16 Support:", torch.cuda.is_bf16_supported())
```


``` bash
watch -n 10 du -sh /workspace/.cache/huggingface/hub/models--Qwen--Qwen3-Embedding-8B
```


פקודות ניטור שימושיות נוספות
ניטור כל המודלים שהורדת:

``` bash
watch -n 10 'du -sh /workspace/.cache/huggingface/hub/models--*'
``` 
ניטור המקום הפנוי ב־Global Volume:


``` bash
watch -n 10 df -h /workspace
``` 
ניטור VRAM
 של ה־A40:

``` bash
watch -n 1 nvidia-smi
``` 
ניטור קבצים שעדיין נמצאים בתהליך הורדה:
``` bash
watch -n 10 'find /workspace/.cache/huggingface/hub -name "*.incomplete" -exec du -h {} \;'
``` 
חשוב להבין את ההבדל
- du — כמה מקום המודל תופס בדיסק.



:
``` bash
pkill -f llama-server; sleep 2; nvidia-smi --query-gpu=memory.used --format=csv
``` 

