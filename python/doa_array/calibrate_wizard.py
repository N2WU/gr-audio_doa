import numpy as np
from gnuradio import gr
import pmt
import json
import time


class calibrate_wizard(gr.sync_block):

    def __init__(self,
                 fs=48000,
                 N=1024,
                 filename="/tmp/doa_calibration.json",
                 angle_steps=None):

        gr.sync_block.__init__(
            self,
            name="DOA Calibration Wizard (Segmented)",
            in_sig=[np.float32] * 4,
            out_sig=None
        )

        # -------------------------
        # config
        # -------------------------
        self.fs = fs
        self.N = N
        self.filename = filename

        # must match 3 segments
        self.angle_steps = angle_steps if angle_steps else [-30, 0, 30]

        # -------------------------
        # timing
        # -------------------------
        self.total_time = 30.0
        self.segment_time = self.total_time / len(self.angle_steps)

        # -------------------------
        # state
        # -------------------------
        self.running = False
        self.start_time = 0.0

        self.segment_index = 0

        # -------------------------
        # accumulation per segment
        # -------------------------
        self.accum = np.zeros((len(self.angle_steps), 3))
        self.count = np.zeros(len(self.angle_steps))

        self.results = []

        # -------------------------
        # trigger
        # -------------------------
        self.message_port_register_in(pmt.intern("trigger"))
        self.set_msg_handler(pmt.intern("trigger"), self.handle_trigger)

        print("[CAL] Segmented wizard ready")
        print("[CAL] Send trigger ONCE to start 30s calibration")

    # ============================================================
    # TRIGGER
    # ============================================================
    def handle_trigger(self, msg):

        if self.running:
            return

        self.running = True
        self.start_time = time.time()

        self.accum[:] = 0
        self.count[:] = 0
        self.results = []

        print("[CAL] START 30s CALIBRATION")

    # ============================================================
    # GCC-PHAT
    # ============================================================
    def gcc(self, a, b):

        A = np.fft.rfft(a)
        B = np.fft.rfft(b)

        R = A * np.conj(B)
        R /= (np.abs(R) + 1e-12)

        cc = np.fft.irfft(R)

        n = len(a) // 2
        cc = np.concatenate((cc[-n:], cc[:n]))

        shift = np.argmax(np.abs(cc)) - n

        return shift / self.fs

    # ============================================================
    # MAIN LOOP
    # ============================================================
    def work(self, input_items, output_items):

        if not self.running:
            return len(input_items[0])

        now = time.time()
        elapsed = now - self.start_time

        # stop condition
        if elapsed >= self.total_time:

            for i, angle in enumerate(self.angle_steps):
                avg = (self.accum[i] / max(self.count[i], 1)).tolist()

                self.results.append({
                    "angle": angle,
                    "tau": avg
                })

            print("[CAL] COMPLETE")
            print(self.results)

            self.save()
            self.running = False
            return len(input_items[0])

        # determine segment
        idx = int(elapsed // self.segment_time)
        idx = min(idx, len(self.angle_steps) - 1)

        # get samples
        N = self.N

        x0 = input_items[0][:N]
        x1 = input_items[1][:N]
        x2 = input_items[2][:N]
        x3 = input_items[3][:N]

        if len(x0) < N:
            return len(input_items[0])

        # GCC-PHAT
        t1 = self.gcc(x1, x0)
        t2 = self.gcc(x2, x0)
        t3 = self.gcc(x3, x0)

        self.accum[idx] += np.array([t1, t2, t3])
        self.count[idx] += 1

        return len(input_items[0])

    # ============================================================
    # SAVE
    # ============================================================
    def save(self):

        data = {
            "fs": self.fs,
            "angles": self.angle_steps,
            "steps": self.results
        }

        with open(self.filename, "w") as f:
            json.dump(data, f, indent=2)

        print("[CAL] Saved to", self.filename)