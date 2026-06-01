#
# Copyright 2008,2009 Free Software Foundation, Inc.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

# The presence of this file turns this directory into a Python package

'''
This is the GNU Radio DOA_ARRAY module. Place your Python package
description here (python/__init__.py).
'''
import os

# import pybind11 generated symbols into the doa_array namespace
try:
    # this might fail if the module is python-only
    from .doa_array_python import *
except ModuleNotFoundError:
    pass

# import any pure python here
from .s_theta import s_theta
from .gcc_phat import gcc_phat
from .gcc_srp import gcc_srp
from .music import music
from .calibrate_wizard import calibrate_wizard
#
