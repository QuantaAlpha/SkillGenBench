#!/usr/bin/env python3
"""NeuroKit_02: Extract ECG R_Peaks and P_Peaks."""

import argparse
import pandas as pd
import neurokit2 as nk
import numpy as np

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--sampling_rate", type=int, default=150)
    args = parser.parse_args()

    print(f"📥 Loading ECG data: {args.input}")
    data = pd.read_csv(args.input)
    ecg = data.iloc[:, 0].values
    
    print(f"📊 Signal length: {len(ecg)} samples")
    print(f"⚙️ Processing ECG (sampling_rate={args.sampling_rate}Hz)...")
    
    signals, info = nk.ecg_process(ecg, sampling_rate=args.sampling_rate)
    
    r_peaks = info.get("ECG_R_Peaks", [])
    p_peaks = info.get("ECG_P_Peaks", [])
    
    r_peaks = [int(x) for x in r_peaks if not np.isnan(x)]
    p_peaks = [int(x) for x in p_peaks if not np.isnan(x)]
    
    print(f"🔍 Found {len(r_peaks)} R peaks, {len(p_peaks)} P peaks")
    
    result = pd.DataFrame({
        "ECG_R_Peaks": [str(r_peaks).replace(" ", "")],
        "ECG_P_Peaks": [str(p_peaks).replace(" ", "")]
    })
    result.to_csv(args.output, index=False)
    print(f"✅ Saved to: {args.output}")

if __name__ == "__main__":
    main()
