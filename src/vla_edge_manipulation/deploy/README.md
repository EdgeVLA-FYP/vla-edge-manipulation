# deploy — stage 3: building the L2–L4 engines

**Does:** exports the frozen checkpoint to ONNX (workstation, CPU-traced), builds TensorRT engines (on the Jetson — engines are GPU-specific), runs INT8 calibration, checks fidelity against L1, logs per-layer precision acceptance.
**In → out:** frozen checkpoint → ONNX → FP32/FP16/INT8 engines + acceptance logs.
**Gates:** G2 (ONNX export), G3 (INT8 layer acceptance).
**Plan:** spec §5.3, roadmap weeks 2, 3, 7.
