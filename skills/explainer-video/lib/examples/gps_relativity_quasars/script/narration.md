<!-- Reference example: GPS, Einstein and quasars (v4, 13.11.2026). Facts and sources: script/facts.md (calc rows:
script/facts_calc.py; the length-of-day curve: script/lod_data.py -> data/lod_monthly.csv). Numbers are written as
the voice must say them; the hook keeps its approved text with digits, spoken forms in config.toml [tts] say.
Colours: satellite / orbit / time on board = orange, ground / Earth / receiver / stations = sky, quasar and radio
signal = purple, attention = yellow. Sign by shape, never by red vs green: solid bar up = runs fast, outlined bar
down = runs slow. One heading line per screen: the chapter title, then the slide headings in the same slot. -->

## [s0_intro] GPS

> A big «GPS»; then an iPhone-style phone with a light map screen (streets, blocks, a park, water), a search bar «Google Maps» and the blue location dot.
[[gps]]GPS. [[phone]]Мы все привыкли, что Google Maps очень точно находит, где ты стоишь, — по спутникам. [[how]]Но задумывался ли ты, как это вообще работает? [[globe]]Как можно вычислить своё положение с помощью спутников, которые несутся [[speed]]со скоростью четыре километра в секунду [[alt]]в двадцати тысячах километров над земным шаром, [[spin]]который сам по себе крутится?!

> The zoom-out reaches the spinning globe with satellites on orbits; counters «3,87 км/с», «20 200 км». Then a thunderstorm: a lightning flash, a counter «1… 2… 3» in seconds, a sound wave reaches a stick figure at a house, «≈ 1 км».
[[idea]]Идея проста, как всё гениальное. [[storm]]Вспомни грозу. [[flash]]Сверкнула молния, и ты считаешь: [[count]]раз, два, три… [[thunder]]На третьей секунде грянул гром — [[km]]значит, молния в километре от тебя. [[delay]]По задержке звука ты знаешь расстояние.

> Satellites send time-stamped signals (expanding circles); the range circles meet at the phone's blue dot.
[[same]]GPS устроен так же. [[repeat]]Каждый спутник без остановки повторяет: «Я здесь, и сейчас ровно столько-то». [[light]]Сигнал летит со скоростью света, и по его задержке телефон узнаёт расстояние до каждого спутника. [[meet]]А сойтись все эти расстояния могут только в одной точке — там, где ты.

> Two pillars rise and move to the top: «где» (satellite icon) and «когда» (clock icon). They stay there through the hook.
[[pillars]]Но весь фокус держится на двух опорах: [[where]]точно знать, где спутники, [[when]]и точно знать время.

## [s0_hook] GPS не может работать

> The two pillars «где» / «когда» stay at the top; each shot below ends by shrinking into a small token under its pillar, and the pillar cracks: axis, day, satellites, continents crack «где»; the clocks crack «когда».
[[cant]]И вот тут, казалось бы, GPS вообще не может работать.

> A globe with its axis tilted, a dashed precession cone; the axis tip slides along the cone; counter «50″ за год», then «≈ 1,5 км».
[[axis]]Ось Земли прецессирует, как у волчка: [[year50]]за год она поворачивается на 50 угловых секунд, [[km]]на поверхности это полтора километра.

> The real length of day (IERS, monthly, 1962-2025), excess over 86 400 s in ms; «1 мс ≈ 0,5 м на экваторе»; «за год: десятки–сотни метров». DATA data/lod_monthly.csv
[[lod]]Длина суток плавает на пару миллисекунд, [[half]]а каждая миллисекунда — это полметра на экваторе. [[sum]]За год набегают десятки, а то и сотни метров.

> Two clocks «на Земле» / «на спутнике» drift apart; counter «14 мс за год»; a light beam along a 0..4 000 km bar.
[[clocks]]Часы на спутниках, хоть и атомные, уплывают на 14 тысячных секунды в год. [[little]]Мало? [[light]]Свет за это время пролетает 4 000 км.

> A satellite high over the globe, «20 000 км», a «?» over it; then two plates spread apart, «до 10 см/год».
[[sats]]А сами спутники висят в 20 000 км над нами. [[where]]Откуда им знать, где они относительно Земли? [[plates]]Да и что такое Земля, если даже континенты едут, до 10 см в год?

> The five slots pulse together; then all of them fly into the blue dot on the map, «± несколько метров».
[[all]]Всё движется, даже время уплывает. [[dot]]Так как же GPS показывает твою точку на карте с точностью до нескольких метров?

[[go]]Давай разбираться.[[pause:0.6]]

## [s1_ranging] Система уравнений и часы телефона

> The equations d_i = c·(t − t_i) appear one by one, one per satellite; a counter «неизвестных: 3 / уравнений: 3».
[[task]]Запишем это как задачу. [[eq]]Для каждого спутника расстояние до него равно скорости света, умноженной на время в пути. [[known]]Где сам спутник, известно: он передаёт это в сигнале. [[three]]Неизвестны три числа, наши координаты. [[need3]]Три неизвестных требуют трёх уравнений, то есть трёх спутников.

> The phone's clock with a badge «±10 мс»; «1 мс → 300 км»; the dot on the map jumps across half a continent, «±3 000 км».
[[catch]]Но есть подвох. [[dt]]Время в пути — это разница между меткой спутника и часами телефона. [[quartz]]А в телефоне обычные кварцевые часы, [[ntp]]и они ошибаются на десяток миллисекунд, а то и больше. [[ms]]Свет за одну миллисекунду пролетает триста километров. [[jump]]Ошибка выйдет в тысячи километров, и с такой точкой карта бесполезна.

> Δt joins every equation; a 4th satellite and a 4th equation; the counter «4 = 4»; the dot snaps back.
[[trick]]Решение простое и гениальное. [[unknown]]Раз мы не знаем точного времени, пусть оно тоже будет неизвестным. [[four]]Тогда неизвестных четыре: три координаты и сдвиг часов телефона. [[sat4]]Добавим четвёртый спутник, и уравнений тоже станет четыре. [[solve]]Система решается, а телефон заодно узнаёт время точнее микросекунды.

> «1 нс ≈ 30 см»; the pill «атомные часы» on a satellite.
[[sats]]Зато сами спутники ошибаться не имеют права: [[ns]]каждая наносекунда их часов — это тридцать сантиметров. [[atomic]]Поэтому на них стоят атомные часы.

> The two pillars «где» / «когда» come back with their cracks; «время» flashes «когда», «положение» flashes «где».
[[two]]Вот и выходит, что от спутников телефону нужны всего две вещи: точное время и точное положение. [[pillars]]Те самые две опоры из начала. [[shaky]]Но мы уже видели, что обе шатаются. [[order]]Разберёмся с каждой по очереди.

## [s2_speed] Сначала время

> The «когда» pillar with its crack; two clocks «на Земле» / «на спутнике» drift apart, «14 мс за год»; «Эйнштейн ×2».
[[time]]Сначала время. [[atomic]]Атомные часы — самые точные часы, какие у нас есть, и всё же на спутнике они уплывают на четырнадцать тысячных секунды в год. [[real]]Дело не в часах: время на орбите и правда течёт иначе. [[einstein]]Причин две, и обе открыл Эйнштейн.

> Earth to scale, the GPS orbit (altitude 20 200 km, radius 26 560 km), the satellite moving at 3,87 км/с, period 11 ч 58 мин.
[[orbit]]Первая — скорость. [[speed]]Спутник делает виток почти ровно за полсуток и несётся почти четыре километра в секунду.

> Formula Δt/t = −v²/2c²; the first rung of the ladder «скорость −7,2» (outlined, down).
[[sr]]Специальная теория относительности: движущиеся часы идут медленнее. [[formula]]Поправка — это квадрат скорости, делённый на два квадрата скорости света. [[tiny]]Меньше одной десятимиллиардной. [[minus]]Но за сутки набегает минус семь и две десятых микросекунды: спутниковые часы отстают.

## [s3_gravity] Вклад второй: гравитация

> Gravity well: the potential curve, the ground clock deep in it, the satellite clock high up.
[[gr]]Общая теория относительности добавляет второй эффект: чем глубже в гравитационном поле, тем медленнее идёт время. [[deep]]Мы на поверхности сидим глубже, спутник — выше, где поле слабее.

> Formula Δt/t ≈ GM/c²·(1/R − 1/r); the second rung «гравитация +45,8» (solid, up).
[[formula]]Разница потенциалов, делённая на квадрат скорости света, — [[plus]]и спутниковые часы уходят вперёд на сорок пять и восемь десятых микросекунды в сутки. [[bigger]]Этот эффект в шесть с лишним раз сильнее первого.

> The third rung «итог +38,6» with the line «45,8 − 7,2 = 38,6 мкс/сут»; then «≈ 14 мс за год».
[[sum]]Складываем оба: сорок пять и восемь минус семь и две — [[net]]в сумме часы на спутнике всё-таки спешат, на тридцать восемь и шесть десятых микросекунды в сутки. [[year]]За год это и есть те самые четырнадцать тысячных секунды.[[pause:0.8]]

## [s4_tuning] Заводская поправка

> «+38,6 мкс/сут» as the reason; the oscillator: «10,23 МГц» -> «10,22999999543 МГц» on the ground; on orbit it ticks at 10,23.
[[fix]]Поэтому часы подкручивают ещё на Земле. [[osc]]Опорный генератор спутника должен давать десять целых двадцать три сотых мегагерца. [[tuned]]Перед запуском его настраивают чуть ниже — на четыре с половиной тысячных доли герца. [[orbit]]А на орбите, благодаря двум эффектам Эйнштейна, он тикает ровно как надо.

## [s5_stations] Кто следит за спутниками

> The globe with the GPS orbit; a satellite with a «?»; ground stations appear around the globe and track it; the control centre computes the orbit and uploads it; the satellite then broadcasts it in every signal («эфемериды»).
[[second]]Со временем разобрались. Теперь вторая опора: где сам спутник? [[blind]]Сам он этого не знает. [[stations]]За спутниками следят наземные станции — их около полутора десятков по всему миру. [[compute]]По их измерениям центр управления считает орбиты [[upload]]и загружает их на спутники, [[broadcast]]а спутник передаёт свою орбиту в каждом сигнале.

> The globe turns with the stations on it; then the «где» pillar with the hook's fact icons (axis, day, plates), which blink on their words.
[[but]]Но где стоят сами станции? [[spin]]Орбиту считают в пространстве, а станции едут вместе с Землёй. [[earth]]А Земля, как мы видели в начале, крутится неровно, качает осью, и даже континенты под станциями ползут.

> Two stations with a dashed «?» link; a quasar far away: «неподвижная опора».
[[where]]Так где именно стоят станции и как в каждый момент повёрнута Земля? [[anchor]]Мерить это от самой Земли нельзя: она движется. Нужна неподвижная опора, и её дают квазары.

## [s6_quasars] Квазары

> Deep sky; a quasar far away: «ядро далёкой галактики · миллиарды световых лет».
[[quasar]]Квазар — это ядро далёкой галактики, яркий радиоисточник в миллиардах световых лет от нас. [[fixed]]Он так далеко, что не сдвигается на небе.

> Two radio telescopes on the globe, thousands of km apart; both record the same noise with maser time stamps.
[[two]]Два радиотелескопа на разных континентах слушают один и тот же квазар. [[noise]]Его сигнал — просто шум, [[maser]]и каждый телескоп пишет его с метками времени от водородного мазера, сверхстабильных атомных часов.

> A plane wavefront reaches one telescope first; the two noise strips slide until they match: the delay τ.
[[front]]Фронт волны приходит к одному телескопу чуть раньше, чем к другому. [[slide]]Записи сдвигают друг относительно друга, пока шум не совпадёт, — это и есть задержка. [[ps]]Её находят с точностью до нескольких пикосекунд — это миллиметры пути света.

> Geometry: τ = B·cos θ / c (the baseline projected on the direction to the quasar).
[[geometry]]А задержка — это чистая геометрия: проекция линии между телескопами на направление к квазару, делённая на скорость света. [[many]]Много квазаров, много пар телескопов, день за днём — [[stations]]и получаются положения станций до миллиметров: [[drift]]видно, как Европа и Северная Америка расходятся на семнадцать миллиметров в год. [[rotation]]И видно, как повёрнута Земля, день за днём.

> The sky with the catalogue (ICRF3: 4536 sources, 303 defining); chain: quasars + telescopes (+ other techniques) -> the Earth's frame and orientation (IERS) -> tracking stations and GPS orbits.
[[catalog]]В каталоге опорных квазаров — около четырёх с половиной тысяч источников. [[iers]]Вместе с другими методами из этого строят общую сетку координат Земли: к ней привязаны и станции слежения, и орбиты навигационных спутников, а квазары задают её поворот в пространстве.

## [s7_final] Ответ

> The hook's five slots return in the hook's order; each gets its answer card: axis + day -> quasars; clocks -> Einstein + the tuned oscillator.
[[back]]Вернёмся к началу. [[axis]]Ось прецессирует, сутки плавают? Поворот Земли меряют по квазарам. [[clocks]]Атомные часы уплывают? Это Эйнштейн, дважды, и генератор подкручивают ещё на Земле.

> Satellites -> ground stations; continents -> the Earth's coordinate frame with station velocities; the phone's clock -> the fourth satellite.
[[sats]]Спутники не знают, где они? За ними следят наземные станции. [[plates]]Континенты едут? Сетку координат Земли пересчитывают с учётом скоростей станций. [[cheap]]А неточные часы самого телефона поправляет четвёртый спутник.

> All answers fly into the blue dot on the map, «± несколько метров».
[[dot]]Так синяя точка и встаёт на карту с точностью до нескольких метров.

> The map zooms out: it is the screen of a phone; the background becomes a night sky. A sailing ship with a sextant, dashed lines to three white stars; the stars morph into purple quasars and the lines now come from the phone.
[[sky]]Всё на Земле движется — поэтому опору ищут на небе. [[sailors]]Веками моряки находили своё место в океане по звёздам. [[phone]]И сегодня каждый телефон с Google Maps в конечном счёте делает то же самое. [[quasars]]Только его звёзды — квазары на краю Вселенной.[[pause:1.5]]
