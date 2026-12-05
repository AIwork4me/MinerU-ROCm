@echo off
set VENV=C:\Users\Rocm\Desktop\Job\Inclusive-JobBot\.runtime\mineru\venv\Scripts\python.exe
set DIR=C:\Users\Rocm\Desktop\Job\MinerU-ROCm\missions\FIN012\evidence\fa00
echo === GPU probe start %date% %time%
"%VENV%" "%DIR%\fa00_probe_gpu.py" > "%DIR%\raw\probe_gpu.log" 2>&1
echo === EP probe start %time%
"%VENV%" "%DIR%\fa00_probe_ep.py" > "%DIR%\raw\probe_ep.log" 2>&1
echo === VLM probe start %time%
powershell -NoProfile -ExecutionPolicy Bypass -File "%DIR%\fa00_probe_vlm.ps1" > "%DIR%\raw\probe_vlm.log" 2>&1
echo === DOCLIB probe start %time%
"%VENV%" "%DIR%\fa00_probe_doclib.py" > "%DIR%\raw\probe_doclib.log" 2>&1
echo === ALL PROBES DONE %time% exit=%ERRORLEVEL%
