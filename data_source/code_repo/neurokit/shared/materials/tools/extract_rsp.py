#!/usr/bin/env python3
"""NeuroKit_03: Extract respiratory features from EOG data."""

import argparse
import pandas as pd
import neurokit2 as nk
import numpy as np

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--sampling_rate", type=int, default=250)
    args = parser.parse_args()

    print(f"📥 Loading EOG data: {args.input}")
    data = pd.read_csv(args.input)
    signal = data.iloc[:, 0].values
    
    print(f"📊 Signal length: {len(signal)} samples")
    print(f"⚙️ Processing RSP signal (sampling_rate={args.sampling_rate}Hz)...")
    
    # Process as respiratory signal
    signals, info = nk.rsp_process(signal, sampling_rate=args.sampling_rate)
    
    # Extract peaks
    peaks = info.get("RSP_Peaks", [])
    peaks = [int(x) for x in peaks if not np.isnan(x)]
    
    # Calculate respiratory rate (peaks per minute)
    duration_seconds = len(signal) / args.sampling_rate
    duration_minutes = duration_seconds / 60
    resp_rate = len(peaks) / duration_minutes if duration_minutes > 0 else 0
    
    # Peak times in seconds
    peak_times = [round(p / args.sampling_rate, 3) for p in peaks]
    
    print(f"🔍 Found {len(peaks)} peaks, rate={resp_rate:.2f} BPM")
    
    result = pd.DataFrame({
        "Mean_Respiratory_Rate_BPM": [round(resp_rate, 2)],
        "Peak_Times_Seconds": [str(peak_times).replace(" ", "")],
        "Number_of_Peaks": [len(peaks)]
    })
    result.to_csv(args.output, index=False)
    print(f"✅ Saved to: {args.output}")

if __name__ == "__main__":
    main()
