#!/usr/bin/env python3
"""
NeuroKit_01 Solution: Extract SCR features from EDA signal.

Task: Extract SCR_Onsets, SCR_Peaks, SCR_Height from EDA signal (sampling_rate=250)
Output format: CSV with columns containing [value1, value2, ...] format.
"""

import argparse
import pandas as pd
import neurokit2 as nk
import numpy as np


def main():
    parser = argparse.ArgumentParser(description="Extract SCR features from EDA signal")
    parser.add_argument("--input", required=True, help="Path to input EDA CSV file")
    parser.add_argument("--output", required=True, help="Path to output CSV file")
    parser.add_argument("--sampling_rate", type=int, default=250, help="Sampling rate in Hz")
    args = parser.parse_args()

    # Load EDA data
    print(f"📥 Loading EDA data from: {args.input}")
    eda_data = pd.read_csv(args.input)
    
    # Get EDA signal (assumes single column or column named 'EDA')
    if 'EDA' in eda_data.columns:
        eda = eda_data['EDA'].values
    else:
        eda = eda_data.iloc[:, 0].values
    
    print(f"📊 Signal length: {len(eda)} samples ({len(eda)/args.sampling_rate:.2f} seconds)")

    # Process EDA signal
    print(f"⚙️ Processing EDA signal (sampling_rate={args.sampling_rate}Hz)...")
    signals, info = nk.eda_process(eda, sampling_rate=args.sampling_rate)

    # Extract SCR features
    scr_onsets = info.get("SCR_Onsets", [])
    scr_peaks = info.get("SCR_Peaks", [])
    scr_height = info.get("SCR_Height", [])
    
    # Remove NaN values
    scr_onsets = [int(x) for x in scr_onsets if not np.isnan(x)]
    scr_peaks = [int(x) for x in scr_peaks if not np.isnan(x)]
    scr_height = [x for x in scr_height if not np.isnan(x)]

    print(f"🔍 Found {len(scr_peaks)} SCR peaks")

    # Format as required: [value1, value2, ...]
    result = pd.DataFrame({
        "SCR_Onsets": [str(scr_onsets).replace(" ", "")],
        "SCR_Peaks": [str(scr_peaks).replace(" ", "")],
        "SCR_Height": [str(scr_height).replace(" ", "")]
    })

    result.to_csv(args.output, index=False)
    print(f"✅ SCR features extracted successfully!")
    print(f"📁 Output saved to: {args.output}")


if __name__ == "__main__":
    main()
