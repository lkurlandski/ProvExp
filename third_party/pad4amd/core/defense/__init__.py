# PATCH (ProvExp): only the models PAD's training uses (the rest are not vendored)
from core.defense.md_dnn import MalwareDetectionDNN
from core.defense.amd_icnn import AdvMalwareDetectorICNN
from core.defense.amd_pad_ma import AMalwareDetectionPAD
