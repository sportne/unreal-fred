# R18.5 · 1 January 2027

[Method and conclusions](README.md). The stationary sample contains 13 core and nine outward viewpoints. The labels on Lafayette, Glide, City and WilliamWalk specify the source camera tick. Each camera stays still for the measurement. Square includes Skyline. Square6 excludes Skyline. Static contains the six additional holds.

Package `973d63f4536b3e6ece273957e916fcc14c713df9293802aeb75823878688714f`

Launcher uses GTX settings at 80%. Native uses the day control at 100%. Both output 1080p. These are whole-system and profile comparisons.

FPS uses total elapsed time. Frame percentiles use nearest ranks. Late counts frames over 1/60 s. Game, render and GPU are medians in ms. Local video memory peaks use scored samples with positive budgets. Missing counts excluded samples.

- GTX launcher (`s185`) GenuineIntel|Intel(R) Core(TM) i7-10700F CPU @ 2.90GHz / NVIDIA GeForce GTX 1650 SUPER / 5.9.0-61469031+++UE5+Release-5.9 / 617.24
  Median process initialization 7.820 s, city map load 6.255 s across five processes with caches intact.
- GTX native (`t185`) GenuineIntel|Intel(R) Core(TM) i7-10700F CPU @ 2.90GHz / NVIDIA GeForce GTX 1650 SUPER / 5.9.0-61469031+++UE5+Release-5.9 / 617.24
  Median process initialization 7.880 s, city map load 6.239 s across five processes with caches intact.
- RTX launcher (`u185`) GenuineIntel|Intel(R) Core(TM) i9-14900KF / NVIDIA GeForce RTX 4090 / 5.9.0-61469031+++UE5+Release-5.9 / 621.47
  Median process initialization 8.110 s, city map load 6.708 s across five processes with caches intact.
- RTX native (`v185`) GenuineIntel|Intel(R) Core(TM) i9-14900KF / NVIDIA GeForce RTX 4090 / 5.9.0-61469031+++UE5+Release-5.9 / 621.47
  Median process initialization 8.240 s, city map load 6.620 s across five processes with caches intact.

## Stationary core and overlapping subsets

| Route | Run | Frames | FPS | p95 ms | p99 ms | Worst ms | Late | Game | Render | GPU | MiB | Missing |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Core | GTX launcher | 1600 | 84.36 | 15.24 | 16.00 | 16.99 | 2 | 1.60 | 5.26 | 11.54 | 1917.91 | 0 |
| Core | GTX native | 1600 | 55.54 | 22.25 | 26.72 | 31.48 | 966 | 1.76 | 6.37 | 16.93 | 1930.32 | 0 |
| Core | RTX launcher | 1600 | 261.67 | 5.87 | 7.22 | 10.59 | 0 | 0.77 | 3.09 | 3.51 | 3723.11 | 0 |
| Core | RTX native | 1600 | 203.89 | 7.74 | 9.42 | 12.37 | 0 | 0.92 | 4.03 | 4.47 | 3564.37 | 0 |
| Square6 | GTX launcher | 960 | 93.08 | 12.47 | 13.76 | 15.74 | 0 | 1.57 | 4.98 | 10.54 | 1917.91 | 0 |
| Square6 | GTX native | 960 | 60.74 | 17.82 | 18.19 | 18.37 | 393 | 1.68 | 5.46 | 16.53 | 1865.74 | 0 |
| Square6 | RTX launcher | 960 | 301.14 | 4.51 | 5.77 | 8.10 | 0 | 0.72 | 2.74 | 3.18 | 3174.90 | 0 |
| Square6 | RTX native | 960 | 228.19 | 6.85 | 8.03 | 10.04 | 0 | 0.82 | 3.50 | 4.15 | 3200.30 | 0 |
| MS01 | GTX launcher | 160 | 83.60 | 13.78 | 15.41 | 15.74 | 0 | 1.67 | 5.69 | 11.64 | 1621.68 | 0 |
| MS01 | GTX native | 160 | 57.35 | 18.21 | 18.35 | 18.37 | 155 | 1.69 | 5.66 | 17.34 | 1467.51 | 0 |
| MS01 | RTX launcher | 160 | 288.24 | 4.40 | 4.98 | 5.81 | 0 | 0.74 | 2.83 | 3.35 | 3148.55 | 0 |
| MS01 | RTX native | 160 | 208.60 | 7.05 | 8.65 | 10.04 | 0 | 0.83 | 3.74 | 4.39 | 3200.30 | 0 |
| Square | GTX launcher | 1120 | 88.29 | 15.21 | 15.66 | 16.12 | 0 | 1.58 | 5.09 | 11.01 | 1917.91 | 0 |
| Square | GTX native | 1120 | 58.06 | 21.70 | 24.11 | 31.48 | 551 | 1.70 | 5.80 | 16.62 | 1930.32 | 0 |
| Square | RTX launcher | 1120 | 284.61 | 5.19 | 6.25 | 8.10 | 0 | 0.73 | 2.85 | 3.27 | 3175.84 | 0 |
| Square | RTX native | 1120 | 214.75 | 7.30 | 8.80 | 12.37 | 0 | 0.87 | 3.77 | 4.26 | 3200.30 | 0 |
| MS02 | GTX launcher | 160 | 93.04 | 11.75 | 12.14 | 12.47 | 0 | 1.58 | 5.11 | 11.20 | 1899.82 | 0 |
| MS02 | GTX native | 160 | 59.22 | 17.75 | 17.88 | 17.97 | 118 | 1.72 | 5.75 | 16.79 | 1746.63 | 0 |
| MS02 | RTX launcher | 160 | 295.64 | 4.44 | 5.57 | 5.77 | 0 | 0.75 | 2.83 | 3.19 | 3152.14 | 0 |
| MS02 | RTX native | 160 | 207.42 | 7.29 | 8.24 | 8.66 | 0 | 0.87 | 3.66 | 4.41 | 2980.15 | 0 |
| MS03 | GTX launcher | 160 | 97.71 | 11.54 | 12.43 | 12.51 | 0 | 1.56 | 4.96 | 10.35 | 1917.91 | 0 |
| MS03 | GTX native | 160 | 62.50 | 16.93 | 17.07 | 17.21 | 22 | 1.64 | 5.43 | 15.97 | 1780.15 | 0 |
| MS03 | RTX launcher | 160 | 326.96 | 4.32 | 5.31 | 5.33 | 0 | 0.69 | 2.69 | 2.66 | 3164.46 | 0 |
| MS03 | RTX native | 160 | 227.15 | 7.01 | 8.02 | 9.28 | 0 | 0.90 | 3.39 | 4.06 | 2991.84 | 0 |
| MS04 | GTX launcher | 160 | 88.74 | 12.29 | 12.61 | 12.78 | 0 | 1.54 | 4.49 | 11.48 | 1809.73 | 0 |
| MS04 | GTX native | 160 | 63.11 | 17.11 | 17.93 | 18.02 | 16 | 1.61 | 4.87 | 15.61 | 1809.19 | 0 |
| MS04 | RTX launcher | 160 | 274.18 | 5.73 | 6.87 | 8.10 | 0 | 0.72 | 2.73 | 3.32 | 3172.71 | 0 |
| MS04 | RTX native | 160 | 241.58 | 6.38 | 7.79 | 7.88 | 0 | 0.86 | 3.30 | 3.84 | 3001.16 | 0 |
| MS05 | GTX launcher | 160 | 103.57 | 10.50 | 10.86 | 10.99 | 0 | 1.54 | 4.82 | 9.99 | 1857.70 | 0 |
| MS05 | GTX native | 160 | 62.51 | 16.76 | 17.11 | 17.13 | 17 | 1.73 | 5.23 | 15.83 | 1848.27 | 0 |
| MS05 | RTX launcher | 160 | 324.45 | 3.84 | 4.36 | 4.39 | 0 | 0.70 | 2.61 | 2.94 | 3174.28 | 0 |
| MS05 | RTX native | 160 | 227.84 | 6.37 | 7.79 | 8.60 | 0 | 0.81 | 3.59 | 4.20 | 3003.29 | 0 |
| MS06 | GTX launcher | 160 | 94.42 | 11.32 | 11.78 | 11.83 | 0 | 1.56 | 5.00 | 11.00 | 1876.02 | 0 |
| MS06 | GTX native | 160 | 60.18 | 17.43 | 17.76 | 17.85 | 65 | 1.74 | 6.21 | 16.60 | 1865.74 | 0 |
| MS06 | RTX launcher | 160 | 304.43 | 4.07 | 4.57 | 4.91 | 0 | 0.70 | 2.71 | 3.18 | 3174.90 | 0 |
| MS06 | RTX native | 160 | 266.84 | 5.67 | 6.65 | 6.96 | 0 | 0.74 | 3.23 | 3.22 | 3003.29 | 0 |
| Skyline | GTX launcher | 160 | 67.44 | 15.73 | 15.91 | 16.12 | 0 | 1.71 | 7.40 | 14.84 | 1121.05 | 0 |
| Skyline | GTX native | 160 | 45.90 | 24.61 | 28.67 | 31.48 | 158 | 2.11 | 10.00 | 21.45 | 1930.32 | 0 |
| Skyline | RTX launcher | 160 | 214.11 | 5.93 | 6.64 | 7.06 | 0 | 0.88 | 4.23 | 4.55 | 3175.84 | 0 |
| Skyline | RTX native | 160 | 158.66 | 9.03 | 12.03 | 12.37 | 0 | 1.10 | 5.36 | 5.95 | 3006.60 | 0 |
| Lafayette-300 | GTX launcher | 80 | 82.17 | 13.56 | 14.85 | 14.85 | 0 | 1.74 | 6.96 | 12.00 | 1061.18 | 0 |
| Lafayette-300 | GTX native | 80 | 51.38 | 22.58 | 23.14 | 23.14 | 79 | 1.89 | 8.60 | 18.55 | 1202.91 | 0 |
| Lafayette-300 | RTX launcher | 80 | 193.44 | 8.11 | 10.59 | 10.59 | 0 | 1.05 | 4.38 | 4.76 | 3421.36 | 0 |
| Lafayette-300 | RTX native | 80 | 158.73 | 8.68 | 10.49 | 10.49 | 0 | 1.15 | 5.27 | 6.03 | 3254.87 | 0 |
| Static | GTX launcher | 480 | 76.42 | 15.39 | 16.32 | 16.99 | 2 | 1.70 | 5.89 | 12.81 | 1727.49 | 0 |
| Static | GTX native | 480 | 50.43 | 23.12 | 28.36 | 29.55 | 415 | 2.02 | 8.55 | 19.76 | 1875.71 | 0 |
| Static | RTX launcher | 480 | 220.25 | 6.78 | 8.51 | 10.59 | 0 | 0.97 | 3.92 | 4.31 | 3723.11 | 0 |
| Static | RTX native | 480 | 182.37 | 8.40 | 9.93 | 10.49 | 0 | 1.05 | 4.62 | 5.28 | 3564.37 | 0 |
| Lafayette-410 | GTX launcher | 80 | 70.72 | 16.32 | 16.99 | 16.99 | 2 | 1.86 | 7.74 | 13.49 | 1456.17 | 0 |
| Lafayette-410 | GTX native | 80 | 48.32 | 23.12 | 29.55 | 29.55 | 79 | 2.13 | 9.74 | 19.79 | 1598.52 | 0 |
| Lafayette-410 | RTX launcher | 80 | 195.80 | 7.09 | 9.69 | 9.69 | 0 | 1.06 | 4.36 | 5.02 | 3714.75 | 0 |
| Lafayette-410 | RTX native | 80 | 155.69 | 9.61 | 10.49 | 10.49 | 0 | 1.12 | 5.31 | 5.97 | 3549.13 | 0 |
| Glide-220 | GTX launcher | 80 | 68.61 | 15.46 | 16.15 | 16.15 | 0 | 1.76 | 6.00 | 15.00 | 1712.25 | 0 |
| Glide-220 | GTX native | 80 | 45.06 | 27.95 | 29.01 | 29.01 | 80 | 2.11 | 9.13 | 21.60 | 1860.22 | 0 |
| Glide-220 | RTX launcher | 80 | 233.20 | 6.02 | 6.33 | 6.33 | 0 | 0.97 | 3.93 | 4.11 | 3719.18 | 0 |
| Glide-220 | RTX native | 80 | 174.26 | 7.67 | 8.42 | 8.42 | 0 | 1.09 | 4.99 | 5.66 | 3561.25 | 0 |
| Glide-400 | GTX launcher | 80 | 71.53 | 14.81 | 15.06 | 15.06 | 0 | 1.74 | 5.86 | 14.05 | 1727.49 | 0 |
| Glide-400 | GTX native | 80 | 48.10 | 23.39 | 27.10 | 27.10 | 80 | 2.21 | 10.24 | 20.70 | 1875.71 | 0 |
| Glide-400 | RTX launcher | 80 | 219.48 | 6.68 | 8.44 | 8.44 | 0 | 0.97 | 3.64 | 4.14 | 3723.11 | 0 |
| Glide-400 | RTX native | 80 | 193.56 | 7.59 | 9.33 | 9.33 | 0 | 1.02 | 4.49 | 4.41 | 3564.37 | 0 |
| City-384 | GTX launcher | 80 | 83.92 | 12.56 | 12.79 | 12.79 | 0 | 1.58 | 5.15 | 11.96 | 1367.73 | 0 |
| City-384 | GTX native | 80 | 52.57 | 23.37 | 26.72 | 26.72 | 78 | 1.82 | 7.45 | 18.30 | 1640.77 | 0 |
| City-384 | RTX launcher | 80 | 241.05 | 6.06 | 7.03 | 7.03 | 0 | 0.89 | 3.35 | 3.99 | 2973.94 | 0 |
| City-384 | RTX native | 80 | 197.17 | 7.77 | 10.13 | 10.13 | 0 | 1.02 | 4.31 | 4.65 | 3079.64 | 0 |
| WilliamWalk-354 | GTX launcher | 80 | 85.25 | 12.81 | 13.19 | 13.19 | 0 | 1.56 | 4.34 | 11.82 | 1379.29 | 0 |
| WilliamWalk-354 | GTX native | 80 | 59.52 | 19.03 | 22.49 | 22.49 | 19 | 1.86 | 6.65 | 16.43 | 1652.86 | 0 |
| WilliamWalk-354 | RTX launcher | 80 | 251.71 | 6.63 | 8.27 | 8.27 | 0 | 0.80 | 2.88 | 3.57 | 2979.83 | 0 |
| WilliamWalk-354 | RTX native | 80 | 238.04 | 7.18 | 9.42 | 9.42 | 0 | 0.87 | 3.16 | 3.83 | 3085.32 | 0 |

## Separate outward holds

| Route | Run | Frames | FPS | p95 ms | p99 ms | Worst ms | Late | Game | Render | GPU | MiB | Missing |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Outside | GTX launcher | 2160 | 107.96 | 11.69 | 13.76 | 18.99 | 6 | 1.60 | 4.19 | 8.91 | 1935.51 | 0 |
| Outside | GTX native | 2160 | 65.50 | 18.73 | 20.22 | 27.79 | 584 | 1.72 | 4.93 | 14.67 | 1930.11 | 0 |
| Outside | RTX launcher | 2160 | 355.50 | 4.02 | 4.88 | 5.87 | 0 | 0.69 | 2.38 | 2.78 | 4129.99 | 0 |
| Outside | RTX native | 2160 | 263.82 | 6.60 | 7.69 | 10.46 | 0 | 0.71 | 2.74 | 3.57 | 4118.63 | 0 |
| JQGrove | GTX launcher | 240 | 131.89 | 8.38 | 8.61 | 8.79 | 0 | 1.52 | 3.86 | 7.67 | 1389.33 | 0 |
| JQGrove | GTX native | 240 | 74.19 | 14.52 | 15.66 | 16.30 | 0 | 1.65 | 4.60 | 13.36 | 1334.55 | 0 |
| JQGrove | RTX launcher | 240 | 420.54 | 3.47 | 3.89 | 4.41 | 0 | 0.66 | 2.21 | 1.97 | 3629.54 | 0 |
| JQGrove | RTX native | 240 | 363.31 | 4.08 | 5.19 | 5.81 | 0 | 0.63 | 2.28 | 2.36 | 3419.73 | 0 |
| FNWillis | GTX launcher | 240 | 134.13 | 8.21 | 8.41 | 9.32 | 0 | 1.53 | 3.82 | 7.48 | 1762.37 | 0 |
| FNWillis | GTX native | 240 | 79.05 | 13.21 | 13.99 | 15.02 | 0 | 1.64 | 4.22 | 12.60 | 1564.71 | 0 |
| FNWillis | RTX launcher | 240 | 431.12 | 2.86 | 3.03 | 3.47 | 0 | 0.64 | 2.35 | 2.05 | 3146.31 | 0 |
| FNWillis | RTX native | 240 | 396.94 | 3.76 | 4.76 | 5.40 | 0 | 0.60 | 2.29 | 2.32 | 3132.14 | 0 |
| IGBend | GTX launcher | 240 | 111.81 | 10.15 | 11.04 | 11.69 | 0 | 1.61 | 4.20 | 8.82 | 1866.07 | 0 |
| IGBend | GTX native | 240 | 69.39 | 15.25 | 15.44 | 15.83 | 0 | 1.71 | 4.38 | 14.30 | 1235.78 | 0 |
| IGBend | RTX launcher | 240 | 356.41 | 3.73 | 4.44 | 5.36 | 0 | 0.68 | 2.49 | 2.64 | 3126.69 | 0 |
| IGBend | RTX native | 240 | 242.62 | 6.60 | 7.39 | 8.26 | 0 | 0.74 | 3.10 | 3.64 | 3155.41 | 0 |
| HVChatham | GTX launcher | 240 | 94.29 | 11.60 | 12.04 | 12.18 | 0 | 1.66 | 5.18 | 10.50 | 1718.12 | 0 |
| HVChatham | GTX native | 240 | 59.32 | 19.85 | 20.28 | 23.53 | 102 | 1.75 | 6.36 | 16.59 | 1480.40 | 0 |
| HVChatham | RTX launcher | 240 | 271.95 | 4.80 | 5.38 | 5.78 | 0 | 0.81 | 2.93 | 3.63 | 2612.70 | 0 |
| HVChatham | RTX native | 240 | 200.61 | 7.38 | 8.22 | 10.46 | 0 | 1.05 | 3.73 | 4.68 | 2560.48 | 0 |
| HVCarter | GTX launcher | 240 | 85.45 | 14.22 | 18.13 | 18.99 | 6 | 1.93 | 6.10 | 11.41 | 1626.95 | 0 |
| HVCarter | GTX native | 240 | 57.35 | 20.11 | 20.81 | 24.87 | 162 | 1.97 | 6.54 | 17.20 | 1930.11 | 0 |
| HVCarter | RTX launcher | 240 | 324.39 | 3.96 | 4.60 | 5.43 | 0 | 0.71 | 2.26 | 3.04 | 2627.73 | 0 |
| HVCarter | RTX native | 240 | 240.14 | 6.63 | 7.60 | 8.60 | 0 | 0.72 | 2.74 | 3.86 | 2590.65 | 0 |
| HSTerrace | GTX launcher | 240 | 126.21 | 8.83 | 9.49 | 10.10 | 0 | 1.53 | 3.66 | 7.90 | 1935.51 | 0 |
| HSTerrace | GTX native | 240 | 71.48 | 15.74 | 15.95 | 16.26 | 0 | 1.66 | 4.05 | 13.73 | 1026.76 | 0 |
| HSTerrace | RTX launcher | 240 | 428.70 | 2.87 | 3.57 | 4.06 | 0 | 0.66 | 2.33 | 2.03 | 4129.99 | 0 |
| HSTerrace | RTX native | 240 | 356.02 | 4.25 | 5.26 | 6.60 | 0 | 0.63 | 2.28 | 2.31 | 4118.63 | 0 |
| DPVisitor | GTX launcher | 240 | 122.16 | 8.98 | 9.31 | 10.04 | 0 | 1.54 | 3.81 | 8.31 | 1175.59 | 0 |
| DPVisitor | GTX native | 240 | 72.76 | 14.77 | 15.34 | 15.34 | 0 | 1.63 | 4.08 | 13.60 | 918.29 | 0 |
| DPVisitor | RTX launcher | 240 | 411.62 | 2.95 | 3.27 | 3.45 | 0 | 0.65 | 2.45 | 2.15 | 3197.10 | 0 |
| DPVisitor | RTX native | 240 | 288.71 | 6.11 | 6.66 | 6.86 | 0 | 0.70 | 2.52 | 3.12 | 3092.03 | 0 |
| EWShop | GTX launcher | 240 | 98.16 | 11.33 | 12.04 | 14.09 | 0 | 1.63 | 4.34 | 10.05 | 1046.47 | 0 |
| EWShop | GTX native | 240 | 60.29 | 17.54 | 22.82 | 23.48 | 80 | 1.88 | 5.99 | 16.43 | 952.11 | 0 |
| EWShop | RTX launcher | 240 | 326.88 | 4.27 | 4.93 | 5.87 | 0 | 0.73 | 2.21 | 2.97 | 3759.16 | 0 |
| EWShop | RTX native | 240 | 214.54 | 7.49 | 7.93 | 9.03 | 0 | 0.94 | 3.67 | 4.12 | 3589.91 | 0 |
| IPorch | GTX launcher | 240 | 92.81 | 11.65 | 11.98 | 16.12 | 0 | 1.62 | 4.20 | 10.89 | 1740.22 | 0 |
| IPorch | GTX native | 240 | 54.82 | 18.99 | 24.92 | 27.79 | 240 | 1.87 | 6.00 | 18.17 | 1546.40 | 0 |
| IPorch | RTX launcher | 240 | 309.39 | 4.36 | 5.20 | 5.68 | 0 | 0.71 | 2.48 | 3.11 | 3578.78 | 0 |
| IPorch | RTX native | 240 | 215.62 | 6.94 | 7.82 | 8.43 | 0 | 0.81 | 3.31 | 4.22 | 3536.73 | 0 |

## Streaming evidence

All timings retain stalls. Confirmed stalls have matching log and counter evidence. Other flush events show timing association only. The absence of a marker does not exclude streaming work. The table includes scored samples only.

| Run | Capture | Confirmed stalls | Total ms | Worst ms | Other flush events |
|---|---|---:|---:|---:|---:|
| GTX launcher | All | 0 | — | — | 0 |
| GTX native | All | 0 | — | — | 0 |
| RTX launcher | All | 0 | — | — | 0 |
| RTX native | All | 0 | — | — | 0 |

## Real-time camera checks

The launch profile used a real 30 Hz limit. Every elapsed frame was longer than 16.67 ms by design. The limiter can contribute to the GPU timer, so use the stationary results for headroom. Both 4.8 km laps include turns in the frame statistics. Speed is measured only during travel. Missing video-memory counters reduce the sample for peak memory only. All timings are retained. There were no on-route streaming flushes or frames over 50 ms.

| Camera | PC | Speed m/s | Frames | p95 ms | p99 ms | Worst ms | Game | Render | GPU | MiB | Missing |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TerraceWalk | GTX | 1.50 | 240 | 33.35 | 33.36 | 33.61 | 1.84 | 4.54 | 32.88 | 1851.29 | 0 |
| WilliamWalk | GTX | 1.50 | 240 | 33.34 | 33.36 | 33.49 | 2.02 | 4.66 | 32.95 | 1739.44 | 0 |
| TerraceWalk | RTX | 1.50 | 240 | 33.35 | 33.44 | 33.58 | 3.11 | 5.56 | 33.20 | 3172.82 | 0 |
| WilliamWalk | RTX | 1.50 | 240 | 33.35 | 33.49 | 34.02 | 2.95 | 5.50 | 33.31 | 3176.20 | 0 |
| Flight lap 1 | GTX | 90.00 | 1628 | 33.35 | 33.37 | 33.51 | 4.02 | 7.69 | 33.18 | 1929.70 | 14 |
| Flight lap 2 | GTX | 90.00 | 1628 | 33.35 | 33.36 | 33.41 | 3.88 | 7.53 | 33.18 | 1940.66 | 14 |
| Flight lap 1 | RTX | 89.99 | 1628 | 33.35 | 33.43 | 33.73 | 3.68 | 6.51 | 33.33 | 4170.07 | 3 |
| Flight lap 2 | RTX | 89.98 | 1628 | 33.35 | 33.50 | 35.16 | 3.75 | 6.69 | 33.31 | 3998.18 | 3 |

Across the four straight legs the GTX recorded 89.998–89.999 m/s and the RTX recorded 89.971–89.995 m/s. The initial move from the spawn point to the route produced a 1.325 s frame on the GTX and 1.377 s on the RTX. The corresponding setup peaks on William and the terrace were 685 and 647 ms on the GTX and 705 and 651 ms on the RTX. These initial camera cuts precede the measured walks and flight.
