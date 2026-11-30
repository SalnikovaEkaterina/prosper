# Справочник тегов PROSPER OpenServer

## PVT (Свойства флюида)
*   `PROSPER.PVT.Input.Solgor` — Газовый фактор (GOR)
*   `PROSPER.PVT.Input.Gnpass` — Удельный вес газа (Specific Gravity of Gas) [citation:19]
*   `PROSPER.PVT.Input.Api` — Плотность нефти в API [citation:19]
*   `PROSPER.PVT.Input.Watsal` — Соленость воды (Water Salinity) [citation:19]
*   `PROSPER.PVT.Input.H2s` — Содержание H2S [citation:19]
*   `PROSPER.PVT.Input.Co2` — Содержание CO2 [citation:19]
*   `PROSPER.PVT.Calc.Presmax` — Максимальное давление в PVT таблице (Внимание: в старых версиях было `MAXPRES`) [citation:7]

## IPR (Приток, Inflow)
*   `PROSPER.SIN.IPR.Single.Vans` — Анизотропия (kv/kh) [citation:20]
*   `PROSPER.SIN.IPR.Single.WellLen` — Длина горизонтального участка [citation:20]
*   `PROSPER.SIN.IPR.Single.MLayDp[0].PRESSURE` — Давление в слое (индекс 0 — первый слой) [citation:12][citation:13]

## VLP (Фонтанные трубы, Outflow)
*   `PROSPER.OUT.VIM.Correlations[0].Test[0].IPRpres[0]` — Давление IPR для точки в VLP корреляции (индексы: корреляция, тест, строка) [citation:12][citation:13]
