#!/usr/bin/env python3
"""Scale-to-zero settings for the Alonso demo (min 0, max 1, short idle delay).

Usage: BASETEN_API_KEY=... python3 set_autoscaling.py MODEL_ID [SCALE_DOWN_DELAY_SECONDS]
Applies to the development deployment (the one `truss push` creates by default).
"""
import json
import os
import sys
import urllib.request

model_id = sys.argv[1]
delay = int(sys.argv[2]) if len(sys.argv) > 2 else 120
body = {"min_replica": 0, "max_replica": 1, "scale_down_delay": delay, "autoscaling_window": 300, "concurrency_target": 4}
req = urllib.request.Request(
    f"https://api.baseten.co/v1/models/{model_id}/deployments/development/autoscaling_settings",
    data=json.dumps(body).encode(),
    method="PATCH",
    headers={"Authorization": f"Bearer {os.environ['BASETEN_API_KEY']}", "Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=60) as resp:
    print(resp.read().decode())
