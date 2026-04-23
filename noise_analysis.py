import sys
import textwrap
import numpy as np
import matplotlib.pyplot as plt

def parse_file(file_path):
    ppg1_all = []
    ppg2_all = []
    print(f"Parsing: {file_path}")
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                if "00006a97" in line.lower() and "value: (0x)" in line:
                    parts = line.split("value: (0x)")
                    if len(parts) > 1:
                        hex_str = parts[1].strip().replace("-", "")
                        pairs = textwrap.wrap(hex_str, 2)
                        
                        if len(pairs) >= 218:
                            ppg1 = [int(pairs[i+2] + pairs[i+1] + pairs[i], 16) for i in range(10, 114, 4)]
                            ppg2 = [int(pairs[i+2] + pairs[i+1] + pairs[i], 16) for i in range(114, 218, 4)]
                            ppg1_all.extend(ppg1)
                            ppg2_all.extend(ppg2)
    except FileNotFoundError:
        print(f"File not found: {file_path}")
    
    return np.array(ppg1_all), np.array(ppg2_all)

# File names based on directory contents
files = {
    "no_finger_no_barrier": 'Data/without finger without gate barrier 3.txt', #"Data/No finger _no gate barrier.txt", #
    "no_finger_with_barrier": 'Data/without finger with gate 3.txt', #"Data/without finger _with gate barrier.txt", 
    "with_finger_no_barrier":"Data/with finger _ no gate 2.txt",# "Data/with finger _no gate barrier.txt",
    "with_finger_with_barrier": "Data/with finger _ with gate 2.txt"#"Data/with finger _with gate barrier.txt"
}



def analyze_and_plot():
    data = {}
    for key, f_name in files.items():
        p1, p2 = parse_file(f_name)
        data[key] = {"ppg1": p1, "ppg2": p2}

    # Helper function to print stats
    def calculate_stats(p1, p2, label):
        print(f"--- Statistics for: {label} ---")
        if len(p1) > 0 and len(p2) > 0:
            mean1, std1 = np.mean(p1), np.std(p1)
            mean2, std2 = np.mean(p2), np.std(p2)
            dc_snr1_linear = mean1 / std1 if std1 > 0 else 0
            dc_snr2_linear = mean2 / std2 if std2 > 0 else 0
            dc_snr1 = 20 * np.log10(dc_snr1_linear) if dc_snr1_linear > 0 else 0
            dc_snr2 = 20 * np.log10(dc_snr2_linear) if dc_snr2_linear > 0 else 0
            
            print(f"PPG1 -> Mean (DC): {mean1:.2f}, Std Dev (AC RMS): {std1:.2f}, DC SNR: {dc_snr1:.2f} dB (Linear: {dc_snr1_linear:.2f}x)")
            print(f"PPG2 -> Mean (DC): {mean2:.2f}, Std Dev (AC RMS): {std2:.2f}, DC SNR: {dc_snr2:.2f} dB (Linear: {dc_snr2_linear:.2f}x)")
        else:
            print("No data extracted for this scenario.")
        print("")

    print("\n\n====== NOISE FLOOR ANALYSIS REPORT ======\n")
    print("1. Scenario: WITHOUT FINGER (Testing Optical Cross-talk / Reflections)")
    print("In this scenario, signal is captured directly from reflections inside the ring architecture.")
    print("Lower Mean (DC) confirms the barrier blocks direct optical leakage.")
    print("Lower Std Dev (AC RMS) indicates a lower noise floor/dark variance.")
    calculate_stats(data['no_finger_no_barrier']['ppg1'], data['no_finger_no_barrier']['ppg2'], "Without Barrier")
    calculate_stats(data['no_finger_with_barrier']['ppg1'], data['no_finger_with_barrier']['ppg2'], "WITH Barrier")

    print("2. Scenario: WITH FINGER (Testing Real World usage)")
    print("In this scenario, the barrier should reduce interference and improve the distinct pulse AC signal.")
    calculate_stats(data['with_finger_no_barrier']['ppg1'], data['with_finger_no_barrier']['ppg2'], "Without Barrier")
    calculate_stats(data['with_finger_with_barrier']['ppg1'], data['with_finger_with_barrier']['ppg2'], "WITH Barrier")

    print("3. Barrier Impact Analysis")
    print("Comparing the Signal and Noise profiles strictly between the 'With Barrier' and 'Without Barrier' hardware states.")
    
    if len(data['no_finger_no_barrier']['ppg1']) > 0 and len(data['no_finger_with_barrier']['ppg1']) > 0:
        print("\n--- WITHOUT FINGER (Noise Floor Change) ---")
        print("Calculated as Std(No_Barrier) / Std(With_Barrier). A factor > 1x means the barrier SUCCESSFULLY REDUCED baseline structural noise.")
        noise_drop_1 = np.std(data['no_finger_no_barrier']['ppg1']) / np.std(data['no_finger_with_barrier']['ppg1'])
        noise_drop_2 = np.std(data['no_finger_no_barrier']['ppg2']) / np.std(data['no_finger_with_barrier']['ppg2'])
        
        db_drop_1 = 20 * np.log10(noise_drop_1)
        db_drop_2 = 20 * np.log10(noise_drop_2)
        print(f"  PPG1 Noise Reduction: {db_drop_1:.2f} dB (Linear Factor: {noise_drop_1:.2f}x)")
        print(f"  PPG2 Noise Reduction: {db_drop_2:.2f} dB (Linear Factor: {noise_drop_2:.2f}x)")

    if len(data['with_finger_no_barrier']['ppg1']) > 0 and len(data['with_finger_with_barrier']['ppg1']) > 0:
        print("\n--- WITH FINGER (Signal Quality Change) ---")
        print("Calculated as Std(With_Barrier) / Std(No_Barrier). A factor > 1x means the barrier INCREASED the captured AC pulse amplitude.")
        sig_imp_1 = np.std(data['with_finger_with_barrier']['ppg1']) / np.std(data['with_finger_no_barrier']['ppg1'])
        sig_imp_2 = np.std(data['with_finger_with_barrier']['ppg2']) / np.std(data['with_finger_no_barrier']['ppg2'])
        
        db_imp_1 = 20 * np.log10(sig_imp_1)
        db_imp_2 = 20 * np.log10(sig_imp_2)
        print(f"  PPG1 AC Signal Improvement: {db_imp_1:.2f} dB (Linear Factor: {sig_imp_1:.2f}x)")
        print(f"  PPG2 AC Signal Improvement: {db_imp_2:.2f} dB (Linear Factor: {sig_imp_2:.2f}x)\n")

    # Plot visualisations
    print("Generating plots...")
    fig, axs = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('PPG Noise and Signal Comparison (Barrier vs No Barrier)', fontsize=16)

    # NO FINGER Freq / Signal comparison
    # We plot the absolute waveforms (zoomed in to see noise floor clearly)
    axs[0, 0].plot(data['no_finger_no_barrier']['ppg1'][:500], label='No Barrier', alpha=0.7)
    axs[0, 0].plot(data['no_finger_with_barrier']['ppg1'][:500], label='With Barrier', alpha=0.7)
    axs[0, 0].set_title('Without Finger - PPG1 Noise Floor (500 samples)')
    axs[0, 0].legend()

    axs[0, 1].plot(data['no_finger_no_barrier']['ppg2'][:500], label='No Barrier', alpha=0.7)
    axs[0, 1].plot(data['no_finger_with_barrier']['ppg2'][:500], label='With Barrier', alpha=0.7)
    axs[0, 1].set_title('Without Finger - PPG2 Noise Floor (500 samples)')
    axs[0, 1].legend()

    # WITH FINGER Signal comparison
    axs[1, 0].plot(data['with_finger_no_barrier']['ppg1'][:500], label='No Barrier', alpha=0.7)
    axs[1, 0].plot(data['with_finger_with_barrier']['ppg1'][:500], label='With Barrier', alpha=0.7)
    axs[1, 0].set_title('With Finger - PPG1 Real Signal (500 samples)')
    axs[1, 0].legend()

    axs[1, 1].plot(data['with_finger_no_barrier']['ppg2'][:500], label='No Barrier', alpha=0.7)
    axs[1, 1].plot(data['with_finger_with_barrier']['ppg2'][:500], label='With Barrier', alpha=0.7)
    axs[1, 1].set_title('With Finger - PPG2 Real Signal (500 samples)')
    axs[1, 1].legend()

    plt.tight_layout()
    plt.savefig('noise_comparison_plot.png')
    print("Plots saved to 'noise_comparison_plot.png'.")

    # Additional Noise Histogram Plots
    fig2, axs2 = plt.subplots(1, 2, figsize=(14, 6))
    fig2.suptitle('Without Finger : Ambient / Cross-talk Noise Histogram', fontsize=16)
    
    axs2[0].hist(data['no_finger_no_barrier']['ppg1'], bins=50, alpha=0.5, label='No Barrier')
    axs2[0].hist(data['no_finger_with_barrier']['ppg1'], bins=50, alpha=0.5, label='With Barrier')
    axs2[0].set_title('PPG1 Distribution')
    axs2[0].legend()

    axs2[1].hist(data['no_finger_no_barrier']['ppg2'], bins=50, alpha=0.5, label='No Barrier')
    axs2[1].hist(data['no_finger_with_barrier']['ppg2'], bins=50, alpha=0.5, label='With Barrier')
    axs2[1].set_title('PPG2 Distribution')
    axs2[1].legend()

    plt.tight_layout()
    plt.savefig('noise_histogram_plot.png')
    print("Histograms saved to 'noise_histogram_plot.png'.")

if __name__ == '__main__':
    analyze_and_plot()
