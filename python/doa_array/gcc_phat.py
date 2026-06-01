import numpy as np
from gnuradio import gr
import pmt
import json
import os


class gcc_phat(gr.sync_block):

    def __init__(self, fs=48000, d0=0.05):

        gr.sync_block.__init__(
            self,
            name="GCC-PHAT DOA (calibrated)",
            in_sig=[np.float32] * 4,
            out_sig=None
        )

        self.fs = fs
        self.d0 = d0

        # Match S(theta) scheduler behavior
        self.counter = 0

        self.cal_file = "/tmp/doa_calibration.json"
        self.tau_cal = np.zeros(3)
        self.cal_loaded = False

        self.load_cal()

        self.doa_smooth = None
        self.alpha = 0.15

        self.message_port_register_out(
            pmt.intern("doa")
        )

    def load_cal(self):

        if os.path.exists(self.cal_file):

            with open(self.cal_file, "r") as f:
                cal = json.load(f)

            self.tau_cal = np.array(
                cal.get("tau", [0, 0, 0])
            )

            self.cal_loaded = True

            print("[GCC] Loaded calibration:", self.tau_cal)

    def gcc(self, a, b):

        A = np.fft.rfft(a)
        B = np.fft.rfft(b)

        R = A * np.conj(B)
        R /= np.abs(R) + 1e-12

        cc = np.fft.irfft(R)

        n = len(a) // 2

        cc = np.concatenate(
            (cc[-n:], cc[:n])
        )

        shift = np.argmax(np.abs(cc)) - n

        return shift / self.fs

    def work(self, input_items, output_items):

        # ---------------------------------
        # Same update throttling as S(theta)
        # ---------------------------------
        self.counter += 1

        if self.counter < 20:
            return len(input_items[0])

        self.counter = 0

        c = 343.0
        N = 320

        # Match S(theta) length check
        if len(input_items[0]) < N:
            return len(input_items[0])

        x0 = input_items[0][:N]
        x1 = input_items[1][:N]
        x2 = input_items[2][:N]
        x3 = input_items[3][:N]

        taus = np.array([
            self.gcc(x1, x0),
            self.gcc(x2, x0),
            self.gcc(x3, x0)
        ])

        if self.cal_loaded:
            taus -= self.tau_cal

        taus = np.clip(
            taus,
            -self.d0 / c,
            self.d0 / c
        )

        sin_theta = (taus * c) / self.d0

        sin_theta = np.clip(
            sin_theta,
            -1.0,
            1.0
        )

        theta = np.mean(
            np.arcsin(sin_theta)
        )

        doa = np.degrees(theta)

        # ---------------------------------
        # Smoothing
        # ---------------------------------
        if self.doa_smooth is None:

            self.doa_smooth = doa

        else:

            diff = (
                (doa - self.doa_smooth + 180.0)
                % 360.0
            ) - 180.0

            self.doa_smooth = (
                self.doa_smooth
                + self.alpha * diff
            ) % 360.0

        self.message_port_pub(
            pmt.intern("doa"),
            pmt.from_double(
                float(self.doa_smooth)
            )
        )

        return len(input_items[0])