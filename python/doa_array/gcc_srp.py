import numpy as np
from gnuradio import gr
import pmt
import json
import os


class gcc_srp(gr.sync_block):

    def __init__(self, fs=48000, d0=0.05):

        gr.sync_block.__init__(
            self,
            name="SRP-PHAT DOA (calibrated)",
            in_sig=[np.float32] * 4,
            out_sig=None
        )

        self.fs = fs
        self.d0 = d0
        self.c = 343.0
        self.counter = 0

        # -------------------------
        # Scheduler throttling
        # -------------------------
        self.counter = 0
        self.update_every = 20

        # -------------------------
        # Calibration
        # -------------------------
        self.cal_file = "/tmp/doa_calibration.json"
        self.tau_cal = np.zeros(3)

        self.load_cal()

        # -------------------------
        # Output message port
        # -------------------------
        self.message_port_register_out(
            pmt.intern("doa")
        )

    # ============================================================
    # Load calibration
    # ============================================================
    def load_cal(self):

        if not os.path.exists(self.cal_file):
            print("[SRP] No calibration file found")
            return

        try:
            with open(self.cal_file, "r") as f:
                cal = json.load(f)

            self.tau_cal = np.array(
                cal.get("tau", [0.0, 0.0, 0.0]),
                dtype=float
            )

            print("[SRP] Loaded calibration:", self.tau_cal)

        except Exception as e:
            print("[SRP] Calibration load failed:", e)

    # ============================================================
    # Main work function
    # ============================================================
    def work(self, input_items, output_items):

        self.counter += 1

        if self.counter < 20:
            return len(input_items[0])

        self.counter = 0

        # ----------------------------------
        # Require enough samples
        # ----------------------------------
        N = 320

        if len(input_items[0]) < N:
            return len(input_items[0])

        # ----------------------------------
        # Grab microphone data
        # ----------------------------------
        x = [
            input_items[0][:N],
            input_items[1][:N],
            input_items[2][:N],
            input_items[3][:N]
        ]

        # ----------------------------------
        # FFT
        # ----------------------------------
        X = [np.fft.rfft(sig) for sig in x]

        freqs = np.fft.rfftfreq(
            N,
            d=1.0 / self.fs
        )

        # ----------------------------------
        # Angle scan
        # ----------------------------------
        theta_scan = np.linspace(
            -np.pi / 2,
            np.pi / 2,
            181
        )

        best_score = -1e30
        best_theta = 0.0

        for theta in theta_scan:

            steering = np.zeros_like(
                X[0],
                dtype=complex
            )

            for m in range(4):

                if m == 0:
                    phase_corr = 1.0
                else:
                    phase_corr = np.exp(
                        -1j
                        * 2.0
                        * np.pi
                        * freqs
                        * self.tau_cal[m - 1]
                    )

                delay = np.exp(
                    -1j
                    * 2.0
                    * np.pi
                    * freqs
                    * (
                        m
                        * self.d0
                        * np.sin(theta)
                        / self.c
                    )
                )

                steering += (
                    X[m]
                    * delay
                    * phase_corr
                )

            power = np.sum(
                np.abs(steering) ** 2
            )

            if power > best_score:
                best_score = power
                best_theta = theta

        doa = np.degrees(best_theta)

        # ----------------------------------
        # Publish estimate
        # ----------------------------------
        self.message_port_pub(
            pmt.intern("doa"),
            pmt.from_double(float(doa))
        )

        return len(input_items[0])