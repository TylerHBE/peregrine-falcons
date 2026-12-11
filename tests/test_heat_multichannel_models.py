import subprocess
import sys
import unittest
from pathlib import Path


class HeatMultichannelModelTests(unittest.TestCase):
    def test_deep_and_convolutional_models_use_weekly_grid_contract(self):
        script = (
            "from src.models.heat_multichannel_deep_network.Train import Training as Deep\n"
            "from src.models.heat_multichannel_conv_network.Train import Training as Conv\n"
            "for trainer in (Deep, Conv):\n"
            "    model = trainer.__new__(trainer).build_model()\n"
            "    assert model.output_shape == (None, 16200)\n"
            "    assert [tuple(t.shape) for t in model.inputs] == [(None, 90, 180, 5)]\n"
        )
        subprocess.run(
            [sys.executable, "-c", script],
            cwd=Path(__file__).resolve().parents[1],
            check=True,
            capture_output=True,
            text=True,
        )


if __name__ == "__main__":
    unittest.main()
