import numpy as np
from gnuradio import gr
import pmt


class music(gr.sync_block):

    def __init__(self, fs=48000, fc=5000, d0=0.05):

        gr.sync_block.__init__(
            self,
            name='DoA Estimator MUSIC (fixed stable)',
            in_sig=[
                np.float32,
                np.float32,
                np.float32,
                np.float32
            ],
            out_sig=None
        )

        self.fs = fs
        self.fc = fc
        self.d0 = d0

        self.counter = 0
        self.message_port_register_out(pmt.intern("doa"))

    def work(self, input_items, output_items):

        # --------------------------
        # SAME UPDATE RATE CONTROL
        # --------------------------
        self.counter += 1
        if self.counter < 20:
            return len(input_items[0])

        self.counter = 0

        n_rx = 4
        c = 343.0
        N_samples = 320

        if len(input_items[0]) < N_samples:
            return len(input_items[0])

        x = np.array([
            input_items[0][:N_samples],
            input_items[1][:N_samples],
            input_items[2][:N_samples],
            input_items[3][:N_samples]
        ])

        # --------------------------
        # FFT
        # --------------------------
        X = np.fft.fft(x, axis=1)
        freqs = np.fft.fftfreq(N_samples, 1 / self.fs)

        # --------------------------
        # band selection (UNCHANGED)
        # --------------------------
        R = 1000
        idx = np.where(
            (freqs >= self.fc - R / 2) &
            (freqs <  self.fc + R / 2)
        )[0]

        if len(idx) < 5:
            return len(input_items[0])

        Xb = X[:, idx]

        # ==========================================================
        # FIX #1: REMOVE BAD FREQUENCY WEIGHTING
        # ==========================================================
        Rxx = np.zeros((n_rx, n_rx), dtype=complex)

        for k in range(Xb.shape[1]):
            vk = Xb[:, k].reshape(n_rx, 1)

            # normalization per snapshot (IMPORTANT FIX)
            vk = vk / (np.linalg.norm(vk) + 1e-12)

            Rxx += vk @ vk.conj().T

        Rxx /= Xb.shape[1]

        # enforce Hermitian symmetry
        Rxx = (Rxx + Rxx.conj().T) / 2

        # --------------------------
        # eigen decomposition
        # --------------------------
        eigvals, eigvecs = np.linalg.eigh(Rxx)

        idx_e = np.argsort(eigvals.real)

        En = eigvecs[:, idx_e[:-1]]

        # --------------------------
        # scan grid (UNCHANGED)
        # --------------------------
        theta_scan = np.linspace(-np.pi / 2, np.pi / 2, 181)

        mic_pos = (np.arange(n_rx) - (n_rx - 1) / 2) * self.d0

        best_theta = 0.0
        best_score = -1e30

        for theta in theta_scan:

            s = np.sin(theta)

            denom = 0.0

            for f in freqs[idx]:

                a = np.zeros(n_rx, dtype=complex)

                for m in range(n_rx):

                    delay = mic_pos[m] * s / c
                    a[m] = np.exp(-1j * 2 * np.pi * f * delay)

                proj = En.conj().T @ a

                # ==================================================
                # FIX #2: USE ENERGY (NOT SUM OF VECTOR NORMS)
                # ==================================================
                denom += np.real(np.vdot(proj, proj))

            P = 1.0 / (denom + 1e-12)

            if P > best_score:
                best_score = P
                best_theta = theta

        # --------------------------
        # output (UNCHANGED)
        # --------------------------
        ang_est = np.degrees(best_theta)

        self.message_port_pub(
            pmt.intern("doa"),
            pmt.from_double(float(ang_est))
        )

        return len(input_items[0])