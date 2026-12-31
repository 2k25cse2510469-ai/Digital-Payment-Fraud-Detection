@echo off
title Digital Payment Fraud Detection Server
echo ======================================================================
echo Starting Digital Payment Fraud Detection & Anomaly Analysis System...
echo ======================================================================
echo.
echo Opening browser at http://127.0.0.1:5000/ ...
start http://127.0.0.1:5000/
echo.
python "%~dp0app.py"
pause
