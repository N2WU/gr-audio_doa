#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 me!.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr
import pmt
import scipy.signal as sg


class s_theta(gr.sync_block):  # other base classes are basic_block, decim_block, interp_block
    """DOA Estimation - S(Theta) Method"""

    def __init__(self, fs=48000, fc=5000, d0=0.05):  # only default arguments here
        """arguments to this function show up as parameters in GRC"""
        gr.sync_block.__init__(
            self,
            name='DoA Estimator S(Theta)',   # will show up in GRC
            in_sig=[
            	np.float32,
            	np.float32,
            	np.float32,
            	np.float32
            	],
            out_sig=None
        )
        # if an attribute with the same name as a parameter is found,
        # a callback is registered (properties work, too).
        self.fs = fs
        self.fc = fc
        self.d0 = d0
        self.counter = 0
        self.message_port_register_out(pmt.intern("doa"))

    def work(self, input_items, output_items):
        """compute DOA"""
        self.counter += 1

        if self.counter < 20:
            return len(input_items[0])

        self.counter = 0

        n_rx = 4
        mic1 = input_items[0]
        mic2 = input_items[1]
        mic3 = input_items[2]
        mic4 = input_items[3]
        
        N_samples = 320
        Ts = 1/self.fs
        alpha = 0.25
        trunc = 4
        Ns = 7
        T = Ns*Ts
        R = 1/T
        R = 1000
        c = 343

        if len(mic1) < N_samples:
            return len(mic1)
        
        x1 = mic1[:N_samples]
        x2 = mic2[:N_samples]
        x3 = mic3[:N_samples]
        x4 = mic4[:N_samples]

        M = int(n_rx) # number of rx
        r = np.array([x1,x2,x3,x4])
        r_fft = np.fft.fft(r, axis=1)

        freqs = np.fft.fftfreq(N_samples, 1/self.fs)

        index = np.where(
            (freqs >= self.fc - R/2) &
            (freqs <  self.fc + R/2)
            )[0]

        if len(index) == 0:
            return len(input_items[0])

        N_bins = len(index)

        fk = freqs[index]

        yk = r_fft[:, index].T
        theta_start = -30
        theta_end = 30
        N_theta = 200
        deg_theta = np.linspace(theta_start,theta_end,N_theta)

        S_theta = np.zeros(N_theta)

        theta_start = np.deg2rad(theta_start)
        theta_end = np.deg2rad(theta_end)
        theta_list = np.linspace(theta_start, theta_end, N_theta) # a list of possible angles
        for n_theta, theta in enumerate(theta_list):
            d_tau = np.sin(theta) * self.d0/c
            S_M = np.exp(-2j * np.pi * d_tau * np.dot(fk.reshape(N_bins, 1), np.arange(M).reshape(1, M)))    # N*M
            SMxYk = np.einsum('ij,ji->i', S_M.conj(), yk.T)
            S_theta[n_theta] = np.real(np.vdot(SMxYk, SMxYk)) #real part
            S_theta[n_theta] = np.abs(S_theta[n_theta])**2 # doesn't necessarily make a difference

        # now do the thing where you plot S(theta)
        # n_path = 1 # number of path
        #S_theta_peaks_idx, _ = sg.find_peaks(S_theta, height=0) #S_theta
        #S_theta_peaks = S_theta[S_theta_peaks_idx] #S_theta
        #theta_m_idx = np.argsort(S_theta_peaks)
        #theta_m = theta_list[S_theta_peaks_idx[theta_m_idx]]
        ang_est = np.rad2deg(theta_list[np.argmax(S_theta)])
        

        self.message_port_pub(
            pmt.intern("doa"),
            pmt.from_double(ang_est)
        )
        return len(input_items[0])
