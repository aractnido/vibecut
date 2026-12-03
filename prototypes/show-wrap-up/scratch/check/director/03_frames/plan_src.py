# (start, cam, roles, framing, (cx,cy,w) start, (cx,cy,w) end, aspect, flash, special)
import math
A = '4:3'
W = '16:9'
S = [
(0.0, 'GoPro1', 'drums+bass', 'DRUMS_BASS_TWO', (2880, 1296, 1152), (2880, 1280, 1000), A, 0, ['fade_in']),
(5.86, 'GoPro1', 'drums', 'DRUMMER', (2820, 1230, 440), (2820, 1230, 400), A, 0, []),
(8.96, 'GoPro2', 'guitar', 'GUITAR_BETWEEN_SILHOUETTES', (1800, 1120, 720), (1800, 1120, 600), A, 0, []),
(15.21, 'GoPro1', 'guitar+drums+bass', 'BAND_WIDE', (2560, 1300, 1760), (2580, 1300, 1600), A, 2, []),
(18.32, 'GoPro1', 'bass', 'BASS_MS', (3000, 1170, 640), (3000, 1160, 580), A, 0, []),
(21.43, 'GoPro2', 'keys', 'KEYS_ON_INSTRUMENT', (1350, 1240, 640), (1350, 1230, 480), A, 0, []),
(27.7, 'GoPro2', 'guitar+drums', 'GUITAR_DRUMMER_TWO', (1880, 1160, 480), (1870, 1155, 440), A, 0, []),
(30.85, 'GoPro1', 'drums', 'DRUMMER', (2820, 1230, 440), (2820, 1230, 400), A, 0, []),
(33.99, 'GoPro1', 'guitar', 'GUITAR_MS', (2100, 1350, 560), (2100, 1330, 500), A, 0, []),
(37.14, 'GoPro2', 'keys+guitar+bass', 'ROOM_WIDE_SILHOUETTES', (1850, 1180, 1280), (1850, 1180, 1180), A, 0, []),
(40.29, 'GoPro1', 'bass', 'BASS_MS', (3000, 1170, 640), (3000, 1160, 580), A, 0, []),
(43.42, 'GoPro2', 'keys', 'KEYS_CU', (1340, 1145, 400), (1340, 1140, 360), A, 0, []),
(46.56, 'GoPro1', 'drums+bass+guitar+keys', 'DRIFT_RHYTHM_TO_SINGERS', (2880, 1280, 640), (2060, 1305, 520), A, 0, []),
(52.9, 'GoPro2', 'keys', 'KEYS_CU', (1340, 1145, 400), (1340, 1140, 360), A, 0, []),
(56.05, 'GoPro1', 'guitar+keys', 'DRIFT_GUITARIST_TO_KEYS', (1960, 1265, 360), (2165, 1300, 360), A, 0, []),
(62.37, 'GoPro1', 'bass', 'BASS_CU', (2990, 1150, 400), (2990, 1145, 360), A, 0, []),
(65.53, 'GoPro2', 'guitar', 'GUITARIST_HEAD_BETWEEN_SILHOUETTES', (1770, 1110, 360), (1770, 1110, 360), A, 0, []),
(68.69, 'GoPro1', 'keys', 'KEYS_CU_OTS', (2165, 1300, 400), (2165, 1300, 360), A, 0, []),
(71.84, 'GoPro1', 'bass+drums', 'BASS_DRUMMER_TWO', (2880, 1280, 640), (2870, 1270, 580), A, 0, []),
(75.02, 'GoPro2', 'keys', 'KEYS_ON_INSTRUMENT', (1350, 1240, 600), (1345, 1200, 480), A, 0, []),
(78.2, 'GoPro1', 'guitar+drums+bass', 'BAND_WIDE', (2560, 1300, 1600), (2560, 1300, 1600), A, 0, []),
(79.8, 'GoPro2', 'guitar', 'GUITAR_MS', (1790, 1170, 480), (1790, 1170, 440), A, 2, []),
(82.98, 'GoPro1', 'drums', 'DRUMMER', (2820, 1230, 400), (2820, 1230, 400), A, 0, []),
(84.57, 'GoPro2', 'keys', 'KEYS_CU', (1340, 1160, 440), (1340, 1150, 400), A, 0, []),
(87.74, 'GoPro1', 'bass', 'BASS_MS', (3000, 1170, 640), (3000, 1160, 560), A, 0, []),
(90.91, 'GoPro2', 'guitar+drums', 'GUITAR_DRUMMER_TWO', (1850, 1160, 480), (1850, 1160, 480), A, 0, []),
(94.06, 'GoPro1', 'bass+drums', 'BASS_DRUMMER_TWO', (2880, 1280, 640), (2880, 1280, 640), A, 0, []),
(97.22, 'GoPro2', 'keys+guitar', 'DRIFT_KEYS_TO_GUITAR', (1340, 1150, 480), (1800, 1160, 480), A, 0, []),
(103.61, 'GoPro1', 'guitar', 'GUITARIST_CU_SINGING', (1960, 1265, 400), (1960, 1265, 360), A, 0, []),
(106.8, 'GoPro2', 'keys', 'KEYS_CU', (1340, 1120, 400), (1340, 1115, 360), A, 0, []),
(109.99, 'GoPro1', 'bass', 'BASS_CU', (2990, 1150, 400), (2990, 1145, 360), A, 0, []),
(113.17, 'GoPro2', 'guitar', 'GUITARIST_MS_SINGING', (1790, 1150, 440), (1790, 1140, 400), A, 0, []),
(116.36, 'GoPro1', 'keys+guitar', 'PUSH_DUET_TO_KEYS', (2100, 1300, 480), (2165, 1300, 360), A, 0, []),
(122.74, 'GoPro2', 'keys+guitar+drums+bass', 'BAND_WIDE', (1850, 1180, 1280), (1850, 1180, 1160), A, 0, []),
(125.91, 'GoPro2', 'guitar+drums', 'GUITAR_DRUMMER_TWO', (1860, 1160, 480), (1860, 1160, 480), A, 0, []),
(129.08, 'GoPro1', 'bass', 'BASS_CU', (2990, 1150, 400), (2990, 1145, 360), A, 0, []),
(132.28, 'GoPro1', 'guitar+keys', 'DUET_TWO', (2060, 1305, 520), (2060, 1305, 480), A, 0, []),
(135.49, 'GoPro2', 'keys', 'KEYS_CU', (1340, 1120, 380), (1340, 1115, 360), A, 0, []),
(137.71, 'GoPro1', 'keys+guitar+drums+bass', 'BAND_WIDE_16x9', (2520, 1300, 1920), (2540, 1300, 1700), W, 2, ['aspect_widen']),
(141.85, 'GoPro2', 'keys+guitar+drums+bass', 'BAND_WIDE_16x9', (1900, 1270, 1600), (1880, 1230, 1440), W, 0, []),
(145.06, 'GoPro1', 'bass', 'BASS_MS_16x9', (2980, 1170, 800), (2980, 1160, 720), W, 0, []),
(148.26, 'GoPro2', 'guitar+drums', 'GUITARIST_MS_16x9', (1800, 1150, 640), (1800, 1150, 580), W, 0, []),
(151.46, 'GoPro1', 'drums', 'DRUMMER_16x9', (2840, 1240, 640), (2840, 1240, 580), W, 0, []),
(154.67, 'GoPro2', 'keys', 'KEYS_16x9', (1340, 1150, 640), (1340, 1140, 540), W, 0, []),
(157.87, 'GoPro1', 'keys+guitar+drums+bass', 'BAND_16x9', (2520, 1380, 1600), (2520, 1380, 1600), W, 0, []),
(161.08, 'GoPro2', 'bass', 'BASS_16x9', (2300, 1150, 640), (2300, 1150, 640), W, 0, []),
(164.26, 'GoPro2', 'guitar+drums', 'GUITAR_DRUMMER_16x9', (1830, 1150, 560), (1830, 1150, 560), W, 0, []),
(165.85, 'GoPro1', 'guitar', 'GUITAR_HANDS_16x9', (2080, 1340, 640), (2080, 1340, 560), W, 2, []),
(169.04, 'GoPro2', 'keys+guitar+drums+bass', 'ROOM_WIDE_16x9', (1900, 1270, 1600), (1900, 1290, 1760), W, 0, []),
(171.36, 'GoPro1', 'guitar', 'GUITARIST_CU_SINGING', (1960, 1265, 400), (1960, 1265, 360), A, 0, ['aspect_narrow']),
(175.45, 'GoPro1', 'bass', 'BASS_CU', (2990, 1150, 400), (2990, 1145, 360), A, 0, []),
(178.65, 'GoPro2', 'keys', 'KEYS_CU', (1340, 1120, 400), (1340, 1115, 360), A, 0, []),
(181.86, 'GoPro1', 'guitar+keys', 'DUET_TWO', (2060, 1305, 560), (2060, 1300, 480), A, 0, []),
(185.06, 'GoPro2', 'guitar', 'GUITARIST_MS_PULL', (1790, 1150, 400), (1800, 1160, 480), A, 0, []),
(188.27, 'GoPro1', 'keys', 'KEYS_CU_OTS', (2165, 1300, 400), (2165, 1300, 360), A, 0, []),
(191.49, 'GoPro1', 'bass+drums', 'BASS_DRUMMER_TWO', (2880, 1280, 640), (2880, 1280, 640), A, 0, []),
(194.69, 'GoPro2', 'keys', 'KEYS_ON_INSTRUMENT', (1345, 1190, 560), (1340, 1140, 440), A, 0, []),
(197.87, 'GoPro1', 'bass', 'BASS_CU', (2990, 1150, 440), (2990, 1145, 360), A, 0, []),
(201.05, 'GoPro2', 'guitar', 'GUITARIST_MS_SINGING', (1790, 1150, 440), (1790, 1140, 400), A, 0, []),
(204.23, 'GoPro1', 'keys', 'KEYS_CU_OTS', (2165, 1300, 380), (2165, 1300, 360), A, 0, []),
(205.82, 'GoPro2', 'keys+guitar+drums+bass', 'BAND_WIDE_PULL_OUT', (1850, 1180, 1100), (1850, 1200, 1400), A, 0, ['fade_out']),
]
END = 210.3


def rect(c, asp):
    cx, cy, w = c
    h = w * 3 / 4 if asp == '4:3' else w * 9 / 16
    return [round(cx - w / 2), round(cy - h / 2), round(cx + w / 2), round(cy + h / 2)]


def interp(a, b, u):
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u,
            math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * u))
