# Facts: every spoken / shown number, its value and its public source

Constants used for the computed rows (`calc`): GM = 3.986004418e14 m³/s² (WGS-84), c = 299 792 458 m/s,
R_eq = 6 378 137 m, GPS orbit semi-major axis a = 26 561.75 km (Ashby, WGS-84 table), geoid potential Φ0/c² =
−6.96927e-10 (Ashby, "clocks on the rotating geoid run slow ... by about seven parts in 10^10"), day = 86 400 s,
sidereal day = 86 164.09 s. All calc rows: `python3 script/facts_calc.py`. Length of day: IERS EOP 20 C04
(<https://hpiers.obspm.fr/iers/eop/eopc04/eopc04.1962-now>, fetched 12.11.2026) -> `python3 script/lod_data.py <file>`
-> `data/lod_monthly.csv` + the yearly drift printed below.

## Intro (s0_intro) and the phone's clock (s1)

| key | spoken / shown | value | source |
|---|---|---|---|
| intro_sat | «несутся со скоростью четыре километра в секунду в двадцати тысячах километров» / 3,87 км/с, 20 200 км | 3.874 km/s; 20 184 km | rows `speed`, `altitude` |
| thunder | «на третьей секунде грянул гром — значит, молния в километре» / 3 с × 343 м/с ≈ 1 км | sound in dry air at 20 °C: 343.2 m/s; 3 s × 343 m/s = 1.03 km | [Wikipedia, Speed of sound](https://en.wikipedia.org/wiki/Speed_of_sound) («343.2 m/s»; lightning: «count the seconds … and divide by 3» for km) |
| shout | «Я здесь, и сейчас ровно столько-то» | every satellite broadcasts its time stamp and its orbit (ephemeris) in the navigation message | rows `broadcast`, `four` |
| meet | «сойтись все эти расстояния могут только в одной точке» | the ranges from several satellites intersect at the receiver (the 4th range also fixes the clock, s1) | Ashby 2003 (navigation equations) |
| pillars | «точно знать, где спутники, и точно знать время» | the two inputs of the navigation equations: satellite positions and time stamps | rows `four`, `broadcast` |
| quartz | «в телефоне обычные кварцевые часы» | phones keep time with a quartz oscillator | general knowledge |
| ntp | «они ошибаются на десяток миллисекунд, а то и больше» / ±10 мс | NTP «can usually maintain time to within tens of milliseconds over the public Internet»; that is the basis for «десяток миллисекунд». A quartz clock left without synchronisation drifts further (typical quartz: ~1 s a day, i.e. ~10 ppm), hence «а то и больше» | [Wikipedia, Network Time Protocol](https://en.wikipedia.org/wiki/Network_Time_Protocol); [Wikipedia, Quartz clock](https://en.wikipedia.org/wiki/Quartz_clock) (accuracy) |
| ms_km | «свет за одну миллисекунду пролетает триста километров» / 1 мс → 300 км | c × 1 ms = 299.8 km | calc |
| err_km | «ошибка выйдет в тысячи километров» / ±3 000 км | c × 10 ms = 2 998 km | calc. NB the picture is the scale of the error (c × clock error), not a solved position |
| rx_time | «телефон заодно узнаёт время точнее микросекунды» / время из GPS < 1 мкс | GPS receivers get the time «within 100 billionths of a second»; the signal-in-space time transfer is ≤ 30 ns (95 %) | [gps.gov, Timing](https://www.gps.gov/applications/timing/); [gps.gov, GPS Accuracy](https://www.gps.gov/systems/gps/performance/accuracy/) |
| sat_ns | «каждая наносекунда их часов — это тридцать сантиметров» / 1 нс ≈ 30 см | c × 1 ns = 30.0 cm | row `ns_cm` |

## Hook (s0) and finale (s7)

| key | spoken / shown | value | source |
|---|---|---|---|
| precession | «за год она поворачивается на 50 угловых секунд» / 50″ за год | general precession 50.3″/yr (one turn in ~26 000 yr) | [Wikipedia, Axial precession](https://en.wikipedia.org/wiki/Axial_precession) («about 50.3 seconds of arc per year») |
| prec_km | «на поверхности это полтора километра» / ≈ 1,5 км | 50.3″ = 2.44e-4 rad × R_eq = 1.56 km | calc. NB 50.3″ is the turn of the Earth's orientation about the precession cone's axis (the standard figure); the axis direction itself moves 50.3″ × sin 23.4° ≈ 20″/yr. The film says «поворачивается», which fits the first reading; the 1.5 km is the arc of a 50″ turn at the Earth's radius |
| lod_float | «длина суток плавает на пару миллисекунд» | daily LOD excess over 86 400 s spans ~2.5–3 ms within a year (e.g. 2016: −0.04 .. +2.48 ms; 2022: −1.60 .. +1.03 ms) | IERS EOP 20 C04 (lod_data.py); [IERS EOP PC](https://hpiers.obspm.fr/eop-pc/earthor/orientation.html) |
| ms_half_m | «каждая миллисекунда — это полметра на экваторе» / 1 мс ≈ 0,5 м | 465.1 m/s × 1 ms = 0.47 m | calc |
| lod_year | «за год набегают десятки, а то и сотни метров» | the Earth's turn vs the nominal 86 400 s day, per calendar year 1962–2025: 1970–1973 +0.99 .. +1.14 s = 460–530 m; 2006–2017 +0.26 .. +0.49 s = 120–230 m; 2018 117 m, 2019 66 m; 2020–2025: net −42 .. −1 m, in-year excursion 16–50 m | IERS EOP 20 C04 (lod_data.py, sum of daily LOD × 465.1 m/s). NB recent years are the low end (tens of metres); «десятки, а то и сотни» holds for the record as a whole |
| clock_year | «уплывают на четырнадцать тысячных секунды в год» (s2), «за год это и есть те самые четырнадцать тысячных секунды» (s3) / +14,1 мс за год, ≈ 14 мс за год | 38.58 µs/day × 365.25 = 14.1 ms/yr (the uncorrected relativistic drift of s2–s4) | calc |
| light_year | «свет за это время пролетает 4 000 км» | c × 14.1 ms = 4 224 km | calc. NB the approved text rounds down: «4 000» is a round figure; the screen shows «> 4 000 км», true for both |
| sat_alt | «висят в 20 000 км над нами» | 20 184 km | row `altitude` |
| plates10 | «континенты едут, до 10 см в год» | relative plate motion typically 0–10 cm/yr | [Wikipedia, Plate tectonics](https://en.wikipedia.org/wiki/Plate_tectonics) («The relative movement of the plates typically ranges from zero to 10 cm annually») |
| final_acc | «с точностью до нескольких метров» / ± несколько метров | typical single-frequency phone accuracy: a few metres | general knowledge; never «до метра» |
| fourth | «неточные часы самого телефона поправляет четвёртый спутник» | the 4th unknown (receiver clock bias) is solved with the 4th range | row `four` |
| itrf_vel | «сетку координат Земли пересчитывают с учётом скоростей станций» | ITRF solutions give station positions AND velocities; realised anew every few years (ITRF2014, ITRF2020) | [Wikipedia, International Terrestrial Reference System and Frame](https://en.wikipedia.org/wiki/International_Terrestrial_Reference_System_and_Frame) |
| vlbi_axis | «ось прецессирует, сутки плавают? Поворот Земли меряют по квазарам» (also s6: квазары задают её поворот) | VLBI on quasars measures UT1 and the celestial pole offsets (precession-nutation); only VLBI measures UT1 accurately | NASA Earthdata (row `ut1_only`); IERS EOP PC |
| sailors | «веками моряки находили своё место в океане по звёздам» | celestial navigation: position at sea from sextant altitudes of stars, Sun, Moon | [Wikipedia, Celestial navigation](https://en.wikipedia.org/wiki/Celestial_navigation); general knowledge |
| phone_quasars | «каждый телефон с Google Maps в конечном счёте делает то же самое. Только его звёзды — квазары» | a phone fix is computed from GNSS orbits given in an Earth-fixed frame aligned to the ITRF; turning that frame against space needs UT1 and the pole offsets, which only VLBI on quasars measures and which GNSS takes from the IERS | rows `ut1_only`, `iers`, `gnss_uses`. NB quasars are galaxy nuclei, not stars, and the phone never observes them: «в конечном счёте» and «его звёзды — квазары» are the deliberate metaphor of this one closing line; the film nowhere else says the phone navigates by stars |

## Tracking stations (s5)

| key | spoken / shown | value | source |
|---|---|---|---|
| stations | «их около полутора десятков по всему миру» | 16 monitoring sites (6 Air Force + 10 NGA; the same page also lists 17: 6 + 11) | [gps.gov, Control Segment](https://www.gps.gov/control-segment) («a master control station, an alternate master control station, 11 command and control antennas, and 16 monitoring sites»). NB the page's own counts differ by one: the film says «около полутора десятков» |
| control | «по их измерениям центр управления считает орбиты и загружает их на спутники» | monitor stations «track GPS satellites as they pass overhead» and «feed observations to the master control station», which «uses global monitor station data to compute the precise locations of the satellites» and «generates navigation messages for upload to the satellites» | gps.gov, Control Segment |
| broadcast | «спутник передаёт свою орбиту в каждом сигнале» / эфемериды | the navigation message carries the satellite's broadcast ephemeris (orbit parameters) | gps.gov (navigation messages); [Navipedia, GPS Navigation Message](https://gssc.esa.int/navipedia/index.php/GPS_Navigation_Message) |

## Ranging, relativity, quasars (s1–s4, s6)

| key | spoken / shown | value | source |
|---|---|---|---|
| net_drift | «сорок пять и восемь минус семь и две … на тридцать восемь и шесть десятых микросекунды в сутки» (s3) / 45,8 − 7,2 = 38,6 мкс/сут, rung «итог +38,6»; s4 recap +38,6 мкс/сут | +38.6 us/day (calc 38.58; fraction +4.4647e-10) | [GPS World, Inside the Box: GPS and Relativity](https://www.gpsworld.com/inside-the-box-gps-and-relativity/) («gain about 38 microseconds per day»); [Navipedia, Relativistic Clock Correction](https://gssc.esa.int/navipedia/index.php/Relativistic_Clock_Correction) («≃ 38 µs/day», offset −4.464e-10); calc |
| ns_cm | «одна наносекунда — тридцать сантиметров» | c × 1 ns = 30.0 cm | calc; [Ashby 2003, Living Reviews in Relativity 6:1](https://pmc.ncbi.nlm.nih.gov/articles/PMC5253894/) («Timing errors of one ns will lead to positioning errors of the order of 30 cm») |
| four | «спутников хотя бы четыре», 3 координаты + часы приёмника | 4 unknowns: x, y, z, receiver clock bias | Ashby 2003 (navigation equations); GPS World |
| altitude | «около двадцати тысяч километров» / 20 200 км | a − R_eq = 20 184 km | Ashby (a₀ = 2.656175e7 m); calc |
| radius | on screen: радиус орбиты 26 560 км | 26 562 km | Ashby |
| period | «почти ровно за полсуток» / 11 ч 58 мин | 2π√(a³/GM) = 11 h 58.0 min (half a sidereal day) | calc |
| speed | «почти четыре километра в секунду» / 3,87 км/с | √(GM/a) = 3.874 km/s | calc; GPS World («about 4 kilometers per second») |
| sr | «минус семь и две десятых микросекунды» / −7,2 мкс/сутки | −v²/2c² = −8.35e-11 → −7.21 us/day | calc; GPS World («lose about 7 microseconds per day») |
| sr_tiny | «меньше одной десятимиллиардной» | 8.35e-11 < 1e-10 | calc |
| gr | «сорок пять и восемь десятых» / +45,8 мкс/сутки | −Φ0/c² − GM/(a c²) = 5.30e-10 → +45.79 us/day | calc (Ashby's Φ0 includes the geoid's rotation); GPS World («gain about 45 microseconds per day») |
| gr_formula | on screen: Δf/f ≈ GM/c²·(1/R − 1/r) | the simple formula gives +45.65 us/day; the exact term with the rotating geoid +45.8 | calc. NB the on-screen formula is the textbook approximation: show it with «≈» |
| ratio | «в шесть с лишним раз сильнее» | 45.8 / 7.2 = 6.3 | calc |
| frac | «четыре с половиной десятимиллиардных» / 4,46·10⁻¹⁰ | 4.4647e-10 | Navipedia (−4.464e-10); calc |
| osc | «десять целых двадцать три сотых мегагерца» / 10,23 МГц | 10.23 MHz nominal | Ashby («f0 = 10.23 MHz»); Navipedia |
| osc_set | on screen: 10,22999999543 МГц | 10.22999999543 MHz | Navipedia (note 1: f0' = 10.22999999543 MHz); GPS World («set to 10.22999999543 megahertz») |
| osc_hz | «на четыре с половиной тысячных герца» | 10.23e6 × 4.4647e-10 = 0.004567 Hz | calc; GPS World («lowered by 0.0045674 hertz») |
| earth_moves | «Земля, как мы видели в начале, крутится неровно, качает осью, и даже континенты под станциями ползут» (s5) / the hook's icons: day, axis, plates | the length of day varies by milliseconds; the axis precesses and the pole wanders (a few metres); plates move by cm/yr | rows `lod_float`, `precession`, `plates10` (hook); [Wikipedia, Polar motion](https://en.wikipedia.org/wiki/Polar_motion); [MIT Haystack, Space Geodesy and VLBI](https://www.haystack.mit.edu/science-posts/space-geodesy-and-vlbi) |
| quasar_dist | «миллиарды световых лет» | quasars: active galactic nuclei at cosmological distances (billions of light-years) | [Charlot et al. 2020, ICRF3, A&A 644, A159](https://arxiv.org/abs/2010.13625) (extragalactic radio sources) |
| maser | «водородный мазер» | VLBI recordings are time-tagged by hydrogen maser clocks | MIT Haystack |
| vlbi_ps | «несколько пикосекунд — это миллиметры пути света» | delay precision of a few ps; 1 ps of light = 0.3 mm, a few ps ≈ 1 mm | [GGOS, Very Long Baseline Interferometry](https://ggos.org/?p=1300) («precision of few trillionth of one second»); calc. NB the brief said ~10 ps: the source says a few ps; «миллиметры» holds for both |
| baseline_mm | «положения станций с точностью до миллиметров» | baseline length error ~2 mm per session | IVS 20-year statistics, [arXiv:2003.03364](https://arxiv.org/pdf/2003.03364) (as summarised by the search); MIT Haystack |
| drift17 | «Европа и Северная Америка расходятся на семнадцать миллиметров в год» / +17 мм/год (Westford – Wettzell) | ≈ 17 mm/yr | MIT Haystack («North America and Europe are presently separating at a steady rate of about 17 millimeters per year») |
| icrf3 | «четыре с половиной тысячи источников» / ICRF3: 4536 (303 опорных) | 4,536 sources at S/X, 303 defining; adopted by the IAU in Aug 2018, in use from 1 Jan 2019 | Charlot et al. 2020 |
| ut1_only | not spoken since v4 (backs `vlbi_axis` and `phone_quasars`) | «Of all the space geodetic techniques, only VLBI accurately measures UT1» | [NASA Earthdata, Beacons in the sky](https://www.earthdata.nasa.gov/news/feature-articles/beacons-sky-help-monitor-earths-orientation-space) (quoted by the search; the page itself refused the fetch) |
| iers | «вместе с другими методами ... общую сетку координат Земли: к ней привязаны станции слежения и орбиты навигационных спутников, а квазары задают её поворот» | the terrestrial frame (ITRF) combines VLBI, SLR, GNSS and DORIS; the IERS publishes it and the Earth orientation parameters; GNSS orbits and tracking stations are expressed in frames aligned to the ITRF (e.g. WGS-84, IGS); the orientation in space comes from VLBI on quasars | [USNO IERS Rapid Service](https://maia.usno.navy.mil/products/daily); [IERS EOP PC](https://hpiers.obspm.fr/eop-pc/earthor/orientation.html); [Wikipedia, International Terrestrial Reference System and Frame](https://en.wikipedia.org/wiki/International_Terrestrial_Reference_System_and_Frame) |
| gnss_uses | «спутниковые системы навигации ими пользуются» | GNSS cannot produce UT1 by itself and relies on the IERS values (VLBI) | Wikipedia, Earth orientation parameters; NASA Earthdata |

Simplifications kept true in the narration: the station positions «до миллиметров» are said for the radio telescopes
(VLBI stations); the terrestrial frame as a whole combines VLBI, satellite laser ranging, GNSS and DORIS, which the
film does not claim otherwise. «Поворот Земли меряют по квазарам» is said about the Earth's rotation angle (UT1) and
the pole offsets, which only VLBI measures accurately (NASA source). The word «интерферометрия» is not spoken.
