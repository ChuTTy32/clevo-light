import unittest

from clevo_light.effects import Profile, frame, mix, rgb


class ColorMathTest(unittest.TestCase):
    def test_rgb_converts_hex_to_channels_in_order(self):
        cases = {
            "#000000": (0, 0, 0),
            "#ffffff": (255, 255, 255),
            "#ff0000": (255, 0, 0),
            "#00ff00": (0, 255, 0),
            "#0000ff": (0, 0, 255),
            "#12aB34": (18, 171, 52),
        }
        for color, expected in cases.items():
            with self.subTest(color=color):
                self.assertEqual(rgb(color), expected)

    def test_mix_returns_each_endpoint_and_the_channel_midpoint(self):
        start = (10, 30, 240)
        end = (110, 250, 40)
        self.assertEqual(mix(start, end, 0), start)
        self.assertEqual(mix(start, end, 0.5), (60, 140, 140))
        self.assertEqual(mix(start, end, 1), end)


class EffectFrameTest(unittest.TestCase):
    def test_solid_respects_the_selected_zone_and_configured_brightness(self):
        profile = Profile(
            mode="solid", level=35, period=12, zones=("#112233", "#445566", "#778899")
        )
        for zone, color in enumerate(((17, 34, 51), (68, 85, 102), (119, 136, 153))):
            with self.subTest(zone=zone):
                self.assertEqual(frame(profile, elapsed=5.0, zone=zone), (color, 0.35))

    def test_off_returns_zero_brightness_even_at_a_nonzero_configured_level(self):
        profile = Profile(
            mode="off", level=80, period=12, zones=("#112233", "#445566", "#778899")
        )
        self.assertEqual(frame(profile, elapsed=5.0, zone=2), ((119, 136, 153), 0))

    def test_breath_reaches_its_dim_phase_and_repeats(self):
        profile = Profile(
            mode="breath", level=60, period=12, colors=("#2468ac", "#224466", "#884422")
        )
        for elapsed, expected in ((0.0, 0.60), (6.0, 0.06), (12.0, 0.60)):
            with self.subTest(elapsed=elapsed):
                color, brightness = frame(profile, elapsed)
                self.assertEqual(color, (36, 104, 172))
                self.assertAlmostEqual(brightness, expected)

    def test_animated_frames_stay_within_configured_brightness_and_rgb_range(self):
        modes = (
            "spectrum", "breath", "gradient", "tide", "aurora", "ember",
            "moon", "pulse", "watercolor", "starlight", "idle",
        )
        for mode in modes:
            profile = Profile(
                mode=mode, level=60, period=12, colors=("#2468ac", "#224466", "#884422")
            )
            for elapsed in (0.0, 1.25, 3.0, 6.0, 8.875, 11.75, 12.0):
                with self.subTest(mode=mode, elapsed=elapsed):
                    color, brightness = frame(profile, elapsed)
                    self.assertEqual(len(color), 3)
                    for channel in color:
                        self.assertIsInstance(channel, int)
                        self.assertGreaterEqual(channel, 0)
                        self.assertLessEqual(channel, 255)
                    self.assertGreaterEqual(brightness, 0.0)
                    self.assertLessEqual(brightness, 0.60)
