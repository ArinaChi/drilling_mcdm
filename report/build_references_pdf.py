"""Сводный список использованных источников.

Записи приведены в порядке первого упоминания в тексте диссертации
(ГОСТ Р 7.0.5-2008 «Библиографическая ссылка», п. 5.2 — отсылка
к источнику по порядковому номеру). Сквозная нумерация 1..108.

Каждый источник в списке имеет хотя бы одну числовую ссылку [N] в
основном тексте диссертации.

Оформление записей — по ГОСТ 7.1-2003 «Библиографическая запись» и
ГОСТ Р 7.0.5-2008 «Библиографическая ссылка».
"""
from __future__ import annotations
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph

from drilling_mcdm.report.pdf_kit import (
    styles, register_fonts, p, on_page,
)


REFS = [
    # [1]
    "Дмитриевский А.Н., Сбоев А.Г., Еремин Н.А., Черников А.Д., Наумов "
    "А.В., Грязнов А.В., Молошников И.А., Бороздин С.О., Сафарова Е.А. Об "
    "увеличении продуктивного времени бурения нефтегазовых скважин с "
    "использованием методов машинного обучения // Георесурсы. — 2020. — Т. "
    "22, № 4. — С. 79–85.",

    # [2]
    "Двойников М.В., Сидоркин Д.И., Юртаев С.Л., Грохотов Е.И., Ульянов "
    "Д.С. Бурение глубоких и сверхглубоких скважин с целью поиска и "
    "разведки новых месторождений полезных ископаемых // Записки Горного "
    "института. — 2022. — Т. 258. — С. 945–955. — DOI: "
    "10.31897/PMI.2022.55.",

    # [3]
    "Al-Dujaili A.N. et al. Optimizing polycrystalline diamond compact bit "
    "selection and drilling parameters for deviated wells in the Majnoon "
    "Field, Iraq // Scientific Reports. — 2025. — Vol. 15. — DOI: "
    "10.1038/s41598-025-87484-9.",

    # [4]
    "Nour M., Elsayed S.K., Mahmoud O. et al. A supervised machine "
    "learning model to select a cost-effective directional drilling tool // "
    "Scientific Reports. — 2024. — Vol. 14. — DOI: "
    "10.1038/s41598-024-76910-z.",

    # [5]
    "Пат. RU 2692369 C1. Российская Федерация, МПК E21B 47/10, E21B 43/30, "
    "G06F 17/00. Способ выбора системы разработки месторождения / Якасов "
    "А.В., Кондаков Д.Е., Рощектаев А.П.; заявитель и патентообладатель ПАО "
    "«Газпром нефть». — № 2018146592; заявл. 26.12.2018; опубл. 24.06.2019. "
    "— Бюл. № 18.",

    # [6]
    "Neskoromnyh V.V., Popova M.S., Golovchenko A.E., Petenev P.G., Liu "
    "Baochang. Method of drilling process control and experimental studies "
    "of resistance forces during bits drilling with PDC cutters // Journal "
    "of Mining Institute. — 2020. — Vol. 245. — URL: "
    "https://cyberleninka.ru/article/n/method-of-drilling-process-control-and-experimental-studies-of-resistance-forces-during-bits-drilling-with-pdc-cutters "
    "(дата обращения: 22.06.2026).",

    # [7]
    "Литвиненко В.С., Двойников М.В. Обоснование выбора параметров режима "
    "бурения скважин роторными управляемыми системами // Записки Горного "
    "института. — 2019. — Т. 235. — С. 24–29. — DOI: "
    "10.31897/PMI.2019.1.24.",

    # [8]
    "Литвиненко В.С., Двойников М.В. Методика определения параметров режима "
    "бурения наклонно прямолинейных участков скважины винтовыми забойными "
    "двигателями // Записки Горного института. — 2020. — Т. 241. — С. "
    "105–112. — DOI: 10.31897/PMI.2020.1.105.",

    # [9]
    "Никитин В.И. Постановка и решение задачи распределения скоростей в "
    "кольцевом пространстве скважины при нелинейно-вязком течении "
    "промывочной жидкости // Записки Горного института. — 2022. — Т. 258. — "
    "С. 964–975. — DOI: 10.31897/PMI.2022.93.",

    # [10]
    "Двойников М.В., Будовская М.Е. Разработка системы заканчивания скважин "
    "с низкими температурами на забое для условий нефтегазовых "
    "месторождений Восточной Сибири // Записки Горного института. — 2022. — "
    "Т. 253. — С. 12–22. — DOI: 10.31897/PMI.2022.4.",

    # [11]
    "Пат. RU 2563856 C2. Российская Федерация, МПК E21B 21/00. Способ "
    "бурения скважин, осложнённых поглощающими горизонтами / Нацепинская "
    "А.М., Гребнева Ф.Н., Ильясов С.Е. и др.; заявитель и патентообладатель "
    "ООО «ЛУКОЙЛ-Инжиниринг». — № 2014105452/03; заявл. 13.02.2014; опубл. "
    "20.09.2015. — Бюл. № 26.",

    # [12]
    "Пат. RU 2494214 C1. Российская Федерация, МПК E21B. Способ "
    "строительства скважины / Хисамов Р.С., Вакула А.Я., Старов О.Е. и др.; "
    "заявитель и патентообладатель ОАО «Татнефть» им. В.Д. Шашина. — № "
    "2012146794/03; заявл. 02.11.2012; опубл. 27.09.2013. — Бюл. № 27.",

    # [13]
    "Volve Field Data Sharing [Электронный ресурс] // Equinor. — URL: "
    "https://www.equinor.com/energy/volve-data-sharing (дата обращения: "
    "02.06.2026). Лицензия CC BY-NC-SA 4.0.",

    # [14]
    "Volve real-time drilling data (pre-processed CSV) [Электронный ресурс] "
    "// University of Stavanger. — URL: "
    "http://www.ux.uis.no/~atunkiel/file_list.html (дата обращения: "
    "02.06.2026).",

    # [15]
    "FORCE 2020 Well Log and Lithofacies Dataset [Электронный ресурс] // "
    "Zenodo. — URL: https://zenodo.org/records/4351156 (дата обращения: "
    "02.06.2026).",

    # [16]
    "Khoshouei M., Bagherpour R., Yari M. et al. A smart look at monitoring while drilling (MWD) and "
    "optimizing using acoustic emission technique (AET) // Scientific "
    "Reports. — 2024. — Vol. 14. — DOI: 10.1038/s41598-024-70717-8.",

    # [17]
    "Тарасова Е.В. Комплексное сопровождение бурения скважин с аномально "
    "высокими пластовыми давлениями // Актуальные проблемы нефти и газа. — "
    "2025. — Т. 16, № 2. — URL: "
    "https://cyberleninka.ru/article/n/kompleksnoe-soprovozhdenie-bureniya-skvazhin-s-anomalno-vysokimi-plastovymi-davleniyami "
    "(дата обращения: 22.06.2026).",

    # [18]
    "Тошниезов Л.Г., Тошов Ж.Б. Анализ теоретических и экспериментальных "
    "исследований в области процесса сальникообразования при бурении "
    "скважин // Горный информационно-аналитический бюллетень. — 2019. — № "
    "11. — URL: "
    "https://cyberleninka.ru/article/n/analiz-teoreticheskih-i-eksperimentalnyh-issledovaniy-v-oblasti-protsessa-salnikoobrazovaniya-pri-burenii-skvazhin "
    "(дата обращения: 22.06.2026).",

    # [19]
    "Пат. RU 2208153 C2. Российская Федерация, МПК E21B. Система управления "
    "процессом бурения / Григашкин Г.А., Кульчицкий В.В., Коновалов А.М., "
    "Инчаков А.В.; заявитель и патентообладатель ЗАО НПФ «Самарские "
    "Горизонты». — № 2001126393/03; заявл. 02.10.2001; опубл. 10.07.2003. — "
    "Бюл. № 19.",

    # [20]
    "Пат. RU 2687668 C1. Российская Федерация, МПК E21B 44/02, E21B 47/02, "
    "G01V 20/00. Способ и система комбинированного сопровождения процесса "
    "бурения скважины / Стищенко С.И., Петраков Ю.А., Соболев А.Е.; "
    "заявитель и патентообладатель ООО «Геонавигационные технологии». — № "
    "2018136493; заявл. 16.10.2018; опубл. 15.05.2019. — Бюл. № 14.",

    # [21]
    "Пат. RU 2558039 C2. Российская Федерация, МПК E21B 7/04, E21B 47/022. "
    "Система предупреждения встречи стволов при кустовом бурении нефтяных и "
    "газовых скважин / Ковалев А.Е.; заявитель и патентообладатель ООО "
    "«БИТАС». — № 2013147174/03; заявл. 22.10.2013; опубл. 27.07.2015. — "
    "Бюл. № 21.",

    # [22]
    "Нуцкова М.В., Сидоров Д.А., Тсикплону Д.Э., Сергеев Г.М., Васильев "
    "Н.И. Исследования буровых растворов на углеводородной основе для "
    "первичного вскрытия продуктивных пластов // Недропользование. — 2019. "
    "— Т. 19, № 2. — URL: "
    "https://cyberleninka.ru/article/n/issledovaniya-burovyh-rastvorov-na-uglevodorodnoy-osnove-dlya-pervichnogo-vskrytiya-produktivnyh-plastov "
    "(дата обращения: 22.06.2026).",

    # [23]
    "Гришковец В.Ю., Давыдов Ю.С., Редкин Т.А., Николаева Л.В., Карпиков "
    "А.В. Преимущества применения буровых растворов на углеводородной "
    "основе при бурении нефтяных и газовых скважин // Науки о Земле и "
    "недропользование. — 2015. — № 1. — С. 17–25. — URL: "
    "https://cyberleninka.ru/article/n/preimuschestva-primeneniya-burovyh-rastvorov-na-uglevodorodnoy-osnove-pri-burenii-neftyanyh-i-gazovyh-skvazhin "
    "(дата обращения: 22.06.2026).",

    # [24]
    "Ламбин А.И., Иванишин В.М., Сираев Р.У., Аверкина Е.В., Шакирова Э.В. "
    "Исследование влияния состава эмульсионных буровых растворов на их "
    "показатели // Науки о Земле и недропользование. — 2015. — № 4 (53). — "
    "URL: "
    "https://cyberleninka.ru/article/n/issledovanie-vliyaniya-sostava-emulsionnyh-burovyh-rastvorov-na-ih-pokazateli "
    "(дата обращения: 22.06.2026).",

    # [25]
    "Хорев В.С., Бойко И.А., Дмитриев А.Ю., Ефимов В.Н., Максимова Ю.А. "
    "Integrated approach in formulating drilling-mud composition for "
    "drilling composite geologic intervals // Территория Нефтегаз. — 2016. "
    "— № 4. — URL: "
    "https://cyberleninka.ru/article/n/integrated-approach-in-formulating-drilling-mud-composition-for-drilling-composite-geologic-intervals "
    "(дата обращения: 22.06.2026).",

    # [26]
    "Холбаев Б.М., Шомуродов Б.Х., Комилов Б.А.У. Классификация реагентов "
    "для регулирования свойств буровых промывочных жидкостей // Проблемы "
    "науки. — 2021. — № 7 (66). — URL: "
    "https://cyberleninka.ru/article/n/klassifikatsiya-reagentov-dlya-regulirovaniya-svoystv-burovyh-promyvochnyh-zhidkostey "
    "(дата обращения: 22.06.2026).",

    # [27]
    "Лысакова Е.И., Минаков А.В., Скоробогатова А.Д., Пряжников М.И. "
    "Сравнительный анализ влияния различных нанодобавок на характеристики "
    "буровых растворов на основе дизельного топлива // Записки Горного "
    "института. — 2026. — Т. 276-1. — URL: "
    "https://cyberleninka.ru/article/n/sravnitelnyy-analiz-vliyaniya-razlichnyh-nanodobavok-na-harakteristiki-burovyh-rastvorov-na-osnove-dizelnogo-topliva "
    "(дата обращения: 22.06.2026).",

    # [28]
    "Bourgoyne A.T., Young F.S. A multiple regression approach to optimal "
    "drilling and abnormal pressure detection // SPE Journal. — 1974. — "
    "Vol. 14, № 4. — P. 371–384.",

    # [29]
    "Jaeger J.C., Cook N.G.W., Zimmerman R.W. Fundamentals of Rock "
    "Mechanics. — 4th ed. — Oxford: Blackwell Publishing, 2007. — 488 p.",

    # [30]
    "Hawkins M.F. A note on the skin effect // Transactions AIME. — 1956. — "
    "Vol. 207. — P. 356–357.",

    # [31]
    "OSPAR Decision 2000/3 on the Use of Organic-Phase Drilling Fluids "
    "(OPFs) and the Discharge of OPF-Contaminated Cuttings. — OSPAR "
    "Commission for the Protection of the Marine Environment of the "
    "North-East Atlantic, 2000.",

    # [32]
    "Teale R. The concept of specific energy in rock drilling // "
    "International Journal of Rock Mechanics and Mining Sciences. — 1965. — "
    "Vol. 2, № 1. — P. 57–73.",

    # [33]
    "Цуприков А.А. Анализ математических моделей механической скорости "
    "проходки для оптимизации процесса бурения нефтегазовых скважин // "
    "Научный журнал КубГАУ. — 2015. — № 107 (03). — С. 1–14.",

    # [34]
    "Щепетов О.А. Системная классификация аварий в бурении // Вестник "
    "Астраханского государственного технического университета. Серия: "
    "Управление, вычислительная техника и информатика. — 2009. — № 2. — С. "
    "36–41.",

    # [35]
    "Saaty T.L. The Analytic Hierarchy Process: Planning, Priority Setting, "
    "Resource Allocation. — New York: McGraw-Hill, 1980. — 287 p.",

    # [36]
    "Chen C.-T. Extensions of the TOPSIS for group decision-making under "
    "fuzzy environment // Fuzzy Sets and Systems. — 2000. — Vol. 114, № 1. "
    "— P. 1–9.",

    # [37]
    "Opricovic S., Tzeng G.-H. Compromise solution by MCDM methods: A "
    "comparative analysis of VIKOR and TOPSIS // European Journal of "
    "Operational Research. — 2004. — Vol. 156, № 2. — P. 445–455.",

    # [38]
    "Roy B. Classement et choix en présence de points de vue multiples (la "
    "méthode ELECTRE) // RAIRO Operations Research. — 1968. — Vol. 2, № V1. "
    "— P. 57–75.",

    # [39]
    "Jiao S., Li W., Li Z., Gai J., Zou L., Su Y. Hybrid physics-machine "
    "learning models for predicting rate of penetration in the Halahatang "
    "oil field, Tarim Basin // Scientific Reports. — 2024. — Vol. 14. — "
    "Article 5957. — DOI: 10.1038/s41598-024-56640-y.",

    # [40]
    "Xiong M., Zheng S., Liu W. et al. A rate of penetration (ROP) "
    "prediction method based on improved dung beetle optimization algorithm "
    "and BiLSTM-SA // Scientific Reports. — 2024. — Vol. 14. — Article "
    "25856. — DOI: 10.1038/s41598-024-75703-8.",

    # [41]
    "Zou Z. et al. An intelligent prediction method for ROP in drilling "
    "based on optimized PSO-BP neural network // Scientific Reports. — "
    "2025. — Vol. 15. — DOI: 10.1038/s41598-025-34885-5.",

    # [42]
    "Riazi M., Mehrjoo H. et al. Modelling rate of "
    "penetration in drilling operations using RBF, MLP, LSSVM, and DT "
    "models // Scientific Reports. — 2022. — Vol. 12. — Article 11650. — "
    "DOI: 10.1038/s41598-022-14710-z.",

    # [43]
    "Cui Z., Taiwo O.L., Aaron P.M. An application of AHP and fuzzy "
    "entropy-TOPSIS methods to optimize upstream petroleum investment in "
    "representative African basins // Scientific Reports. — 2024. — Vol. "
    "14. — Article 6956. — DOI: 10.1038/s41598-024-57445-9.",

    # [44]
    "Raed L., Mahdi I. et al. Innovative BWM–TOPSIS-based approach to determine "
    "the optimum delivery method for offshore projects // Scientific "
    "Reports. — 2025. — Vol. 15. — DOI: 10.1038/s41598-025-95710-7.",

    # [45]
    "СН 2.2.4/2.1.8.562-96. Шум на рабочих местах, в помещениях жилых, "
    "общественных зданий и на территории жилой застройки.",

    # [46]
    "Методические рекомендации по написанию экономического раздела "
    "дипломного проекта (Приложение 4 к приказу от 19.11.2025 № 774-адм) / "
    "Санкт-Петербургский горный университет императрицы Екатерины II, Совет "
    "по формированию экономических компетенций обучающихся. — СПб., 2025. — "
    "4 с.",

    # [47]
    "Указ Президента Российской Федерации от 19.04.2017 № 176 «О Стратегии "
    "экологической безопасности Российской Федерации на период до 2025 "
    "года».",

    # [48]
    "Литвиненко В.С., Цветков П.С., Двойников М.В., Буслаев Г.В. Барьеры "
    "реализации водородных инициатив в контексте устойчивого развития "
    "глобальной энергетики // Записки Горного института. — 2020. — Т. 244. "
    "— С. 428–438. — DOI: 10.31897/PMI.2020.4.5.",

    # [49]
    "Картвелишвили В.М., Лебедюк Э.А. Метод анализа иерархий: критерии и "
    "практика // Вестник Российского экономического университета имени Г.В. "
    "Плеханова. — 2013. — № 6 (60). — С. 97–112.",

    # [50]
    "Богачева А.М., Рыбакова Е.С. Проблемы применения метода анализа "
    "иерархий при принятии решений // Актуальные проблемы авиации и "
    "космонавтики. — 2014. — Т. 2, № 10. — С. 113–115.",

    # [51]
    "Сеидова И., Мамедова Л. Применение метода TOPSIS для принятия решений "
    "// Sciences of Europe. — 2023. — № 112. — С. 63–67. — DOI: "
    "10.5281/zenodo.7708531.",

    # [52]
    "Mardani A., Jusoh A., Zavadskas E.K. Fuzzy multiple criteria "
    "decision-making techniques and applications — Two decades review from "
    "1994 to 2014 // Expert Systems with Applications. — 2015. — Vol. 42, № "
    "8. — P. 4126–4148.",

    # [53]
    "Wang C.-N., Nguyen H.-P., Dang T.-T. Offshore wind power station (OWPS) site "
    "selection using a two-stage MCDM-based spherical fuzzy set approach // "
    "Scientific Reports. — 2022. — Vol. 12. — Article 4140. — DOI: "
    "10.1038/s41598-022-08257-2.",

    # [54]
    "Jeon J., Krishnan S., Yoon J. et al. An innovative probabilistic hesitant "
    "fuzzy set MCDM perspective for selecting flexible packaging bags after "
    "the prohibition on single-use plastics // Scientific Reports. — 2023. "
    "— Vol. 13. — DOI: 10.1038/s41598-023-37200-2.",

    # [55]
    "Jokar F., Jalali Varnamkhasti M., Hadi-Vencheh A. A new ELECTRE method "
    "based on left and right score for multicriteria decision-making // "
    "Heliyon. — 2023. — Vol. 9, № 11. — Article e21561. — DOI: "
    "10.1016/j.heliyon.2023.e21561.",

    # [56]
    "Подоплелова Е.С. Анализ методов многокритериального принятия решений "
    "на примере задачи ранжирования // Известия Южного федерального "
    "университета. Технические науки. — 2023. — № 3 (233). — URL: "
    "https://cyberleninka.ru/article/n/analiz-metodov-mnogokriterialnogo-prinyatiya-resheniy-na-primere-zadachi-ranzhirovaniya "
    "(дата обращения: 22.06.2026).",

    # [57]
    "Миронова Н.А. Интеграция модификаций метода анализа иерархии для "
    "систем поддержки принятия групповых решений // Радіоелектроніка, "
    "інформатика, управління. — 2011. — № 2 (25). — URL: "
    "https://cyberleninka.ru/article/n/integratsiya-modifikatsiy-metoda-analiza-ierarhii-dlya-sistem-podderzhki-prinyatiya-gruppovyh-resheniy "
    "(дата обращения: 22.06.2026).",

    # [58]
    "Нартя А.А., Босюк В.Н. Многокритериальные методы в управлении "
    "закупками: выбор поставщиков химических реактивов для малых химических "
    "предприятий // Дискуссия. — 2024. — № 12 (133). — URL: "
    "https://cyberleninka.ru/article/n/mnogokriterialnye-metody-v-upravlenii-zakupkami-vybor-postavschikov-himicheskih-reaktivov-dlya-malyh-himicheskih-predpriyatiy "
    "(дата обращения: 22.06.2026).",

    # [59]
    "Бурмистров К.В., Осинцев Н.А., Рахмангулов А.Н., Юсупов М.Э. "
    "Многокритериальный анализ стратегий устойчивого развития глубоких "
    "карьеров // Известия Томского политехнического университета. "
    "Инжиниринг георесурсов. — 2023. — Т. 334, № 12. — URL: "
    "https://cyberleninka.ru/article/n/mnogokriterialnyy-analiz-strategiy-ustoychivogo-razvitiya-glubokih-karierov "
    "(дата обращения: 22.06.2026).",

    # [60]
    "Zhao H. et al. A multi-dimensional evaluation model for power "
    "enterprise procurement performance based on fuzzy analytic hierarchy "
    "process and TOPSIS integration // Scientific Reports. — 2025. — Vol. "
    "15. — DOI: 10.1038/s41598-025-25042-z.",

    # [61]
    "Zhang J., Wu L., Zhang T. et al. Systemic and dynamic risk analysis of drilling "
    "construction based on Bayesian network and system dynamics model // "
    "Scientific Reports. — 2025. — Vol. 15. — DOI: "
    "10.1038/s41598-025-13070-8.",

    # [62]
    "Ranjbar M., Effati S. Group decision making in the analytic hierarchy "
    "process by hesitant fuzzy numbers // Scientific Reports. — 2023. — "
    "Vol. 13. — DOI: 10.1038/s41598-023-49076-3.",

    # [63]
    "Ashraf S., Sohail M., Choudhary R. et al. A model for emergency supply "
    "management under extended EDAS method and spherical hesitant fuzzy "
    "soft aggregation information // Scientific Reports. — 2023. — Vol. 13. "
    "— Article 8375. — DOI: 10.1038/s41598-023-35390-3.",

    # [64]
    "Li L. et al. Three-way group decisions using evidence theory under "
    "hesitant fuzzy linguistic environment // Scientific Reports. — 2023. — "
    "Vol. 13. — DOI: 10.1038/s41598-023-49086-1.",

    # [65]
    "Zeng W., Cui H., Liu Y., Yin Q., Xu Z. Some novel distance measures "
    "between dual hesitant fuzzy sets and their application in medical "
    "diagnosis // International Journal of Intelligent Systems. — 2022. — "
    "Vol. 37, № 11. — P. 9843–9861. — DOI: 10.1002/int.22960.",

    # [66]
    "Gao F. et al. An integrated multi-criteria decision-making method "
    "using dual hesitant fuzzy sets with application for unmanned aerial "
    "vehicle selection // Scientific Reports. — 2025. — Vol. 15. — DOI: "
    "10.1038/s41598-025-95981-0.",

    # [67]
    "Bilal M., Popa I.-L. et al. A novel hesitant fuzzy tensor-based group decision-making "
    "approach with application to heterogeneous wireless network evaluation "
    "// Scientific Reports. — 2025. — Vol. 15. — DOI: "
    "10.1038/s41598-025-15496-6.",

    # [68]
    "Liu J., Xu D. et al. Logging-data-driven lithology identification of "
    "conglomerate reservoir by the assistance of integrated machine "
    "learning methods // Scientific Reports. — 2025. — Vol. 15. — DOI: "
    "10.1038/s41598-025-27640-3.",

    # [69]
    "Xiao Y., Zhou T., Su H. et al. Research and application of quantitative model for "
    "optimal well trajectory selection // Scientific Reports. — 2025. — "
    "Vol. 15. — DOI: 10.1038/s41598-025-26879-0.",

    # [70]
    "Gomaa S., Soliman A. et al. Machine learning models for estimating the "
    "overall oil recovery of waterflooding operations in heterogeneous "
    "reservoirs // Scientific Reports. — 2025. — Vol. 15. — DOI: "
    "10.1038/s41598-025-97235-5.",

    # [71]
    "Rodriguez-Torrado R., Ruiz P., Cueto-Felgueroso L. et al. "
    "Physics-informed attention-based neural network for hyperbolic partial "
    "differential equations: application to the Buckley–Leverett problem // "
    "Scientific Reports. — 2022. — Vol. 12. — DOI: "
    "10.1038/s41598-022-11058-2.",

    # [72]
    "Gomaa S. et al. Machine learning prediction of methane, nitrogen, and "
    "natural gas mixture viscosities under normal and harsh conditions // "
    "Scientific Reports. — 2024. — Vol. 14. — Article 15155. — DOI: "
    "10.1038/s41598-024-64752-8.",

    # [73]
    "Li W., Zhang T., Liu X. et al. Machine learning-based fracturing "
    "parameter optimization for horizontal wells in Panke field shale oil "
    "// Scientific Reports. — 2024. — Vol. 14. — Article 6046. — DOI: "
    "10.1038/s41598-024-56660-8.",

    # [74]
    "Mohammed M.A.A., Flores Y.G., Szabó N.P., Szűcs P. Assessing "
    "heterogeneous groundwater systems: Geostatistical interpretation of "
    "well logging data for estimating essential hydrogeological parameters "
    "// Scientific Reports. — 2024. — Vol. 14. — Article 7314. — DOI: "
    "10.1038/s41598-024-57435-x.",

    # [75]
    "Hossain S., Rahman N., Shekhar H. Sedimentological and petrophysical "
    "characterization of the Bokabil formation in the Surma Basin for CO₂ "
    "storage capacity estimation // Scientific Reports. — 2024. — Vol. 14. "
    "— Article 16416. — DOI: 10.1038/s41598-024-66373-7.",

    # [76]
    "Taghdimi R. et al. Formulating a novel drilling mud using bio-polymers, "
    "nanoparticles, and SDS and investigating its rheological behavior, "
    "interfacial tension, and formation damage // Scientific Reports. — "
    "2023. — Vol. 13. — DOI: 10.1038/s41598-023-39257-5.",

    # [77]
    "Ali M.A.H. et al. Environmental impact assessment of leachate from "
    "mining tailings using electrical resistivity imaging // Scientific "
    "Reports. — 2025. — Vol. 15. — DOI: 10.1038/s41598-025-08030-1.",

    # [78]
    "Hegab M.A. et al. Mineral exploration and environmental impact "
    "assessment in the Jabal Hamadat Area, Central Eastern Desert, Egypt, "
    "using remote sensing and airborne radiometric data // Scientific "
    "Reports. — 2024. — Vol. 14. — DOI: 10.1038/s41598-024-71387-2.",

    # [79]
    "Zhu J., Jiao Z. et al. A Pythagorean fuzzy MCDM model for evaluating career "
    "happiness in sports by selecting a suitable sport // Scientific "
    "Reports. — 2025. — Vol. 15. — DOI: 10.1038/s41598-025-05558-0.",

    # [80]
    "Palanikumar M., Kausar N. et al. Complex Diophantine interval-valued Pythagorean normal "
    "set for decision-making processes // Scientific Reports. — 2024. — "
    "Vol. 14. — DOI: 10.1038/s41598-024-82532-2.",

    # [81]
    "Gao F. et al. A 2-dimension linguistic Pythagorean fuzzy "
    "decision-making method with application to unmanned aerial vehicle "
    "contribution assessment // Scientific Reports. — 2025. — Vol. 15. — "
    "DOI: 10.1038/s41598-025-19431-7.",

    # [82]
    "Ullah K. et al. Multi-experts decision support system for recycling "
    "of waste material using some circular Pythagorean fuzzy Muirhead means "
    "// Scientific Reports. — 2025. — Vol. 15. — DOI: "
    "10.1038/s41598-025-18521-w.",

    # [83]
    "Dargi M., Khamehchi E., Kalatehno J.M. Optimizing acidizing design and "
    "effectiveness assessment with machine learning for predicting "
    "post-acidizing permeability // Scientific Reports. — 2023. — Vol. 13. "
    "— Article 11851. — DOI: 10.1038/s41598-023-39156-9.",

    # [84]
    "Еремин Н.А., Селенгинский Д.А. О возможностях применения методов "
    "искусственного интеллекта в решении нефтегазовых задач // Известия "
    "Тульского государственного университета. Науки о Земле. — 2023. — № 1. "
    "— URL: "
    "https://cyberleninka.ru/article/n/o-vozmozhnostyah-primeneniya-metodov-iskusstvennogo-intellekta-v-reshenii-neftegazovyh-zadach "
    "(дата обращения: 22.06.2026).",

    # [85]
    "Li W., Yang Y., Fan D., Zhou Y. Intelligent recognition method for "
    "drilling conditions of deep formation based on LSTM neural network // "
    "Discover Applied Sciences. — 2025. — DOI: 10.1007/s42452-025-08001-1.",

    # [86]
    "Shahani N.M., Zheng X., Wei X. et al. Hybrid machine learning approach "
    "for accurate prediction of the drilling rate index // Scientific "
    "Reports. — 2024. — Vol. 14. — Article 24080. — DOI: "
    "10.1038/s41598-024-75639-z.",

    # [87]
    "Mahetaji M., Brahma J. et al. Enhancing wellbore stability through machine learning "
    "for sustainable hydrocarbon exploitation // Scientific Reports. — "
    "2025. — Vol. 15. — DOI: 10.1038/s41598-025-17588-9.",

    # [88]
    "Saadeldin R., Gamal H., Elkatatny S. Detecting downhole vibrations "
    "through drilling horizontal sections: machine learning study // "
    "Scientific Reports. — 2023. — Vol. 13. — Article 6204. — DOI: "
    "10.1038/s41598-023-33411-9.",

    # [89]
    "Dowlatabadi M., Azizi S., Dehbashi H., Sadeqi M. A novel neural-evolutionary framework for "
    "predicting weight on the bit in drilling operations // Scientific "
    "Reports. — 2023. — Vol. 13. — DOI: 10.1038/s41598-023-45760-6.",

    # [90]
    "Zhao Z., Ye J., Rahim M. et al. Quasirung orthopair fuzzy "
    "linguistic sets and their application to multi-criteria decision "
    "making // Scientific Reports. — 2024. — Vol. 14. — DOI: "
    "10.1038/s41598-024-76112-7.",

    # [91]
    "Rahimi F., Sadeghi-Niaraki A., Ghodousi M., Abuhmed T., Choi S.-M. "
    "Temporal dynamics of urban gas pipeline risks: a data-driven "
    "spatiotemporal assessment framework // Scientific Reports. — 2024. — "
    "Vol. 14. — Article 5509. — DOI: 10.1038/s41598-024-56136-9.",

    # [92]
    "Mandali H., Keighobadi E. et al. Machine learning and Bayesian network based on "
    "fuzzy AHP framework for risk assessment in process units // Scientific "
    "Reports. — 2025. — Vol. 15. — DOI: 10.1038/s41598-025-25690-1.",

    # [93]
    "Ghorbani S., Bour K., Javdan R. Applying the PROMETHEE II, WASPAS, and CoCoSo models "
    "for assessment of geotechnical hazards in TBM tunneling // Scientific "
    "Reports. — 2024. — Vol. 14. — DOI: 10.1038/s41598-024-84826-x.",

    # [94]
    "Hezam I.M., Ali A.M. et al. Digital twin and fuzzy framework for supply chain "
    "sustainability risk assessment and management in supplier selection // "
    "Scientific Reports. — 2024. — Vol. 14. — DOI: "
    "10.1038/s41598-024-67226-z.",

    # [95]
    "Mishra A.R., Rani P. Fermatean fuzzy score function and distance "
    "measure based group decision making framework for household waste "
    "recycling plant location selection // Scientific Reports. — 2024. — "
    "Vol. 14. — DOI: 10.1038/s41598-024-78158-z.",

    # [96]
    "Sun S., Bai W. et al. Exploring the predictive performance of deep learning "
    "for fracturing fluid flowback and shale gas production // Scientific "
    "Reports. — 2025. — Vol. 15. — DOI: 10.1038/s41598-025-26761-z.",

    # [97]
    "Рябчиков С.Я. Оптимизация режимных параметров при бурении скважин "
    "упрочнённым алмазным породоразрушающим инструментом // Известия "
    "Томского политехнического университета. — 2011. — Т. 318, № 1. — URL: "
    "https://cyberleninka.ru/article/n/optimizatsiya-rezhimnyh-parametrov-pri-burenii-skvazhin-uprochnennym-almaznym-porodorazrushayuschim-instrumentom "
    "(дата обращения: 22.06.2026).",

    # [98]
    "Вервекин А.В. К вопросу автоматизации процесса бурения нефтяных и "
    "газовых скважин винтовыми забойными двигателями // Недропользование. — "
    "2014. — № 10. — URL: "
    "https://cyberleninka.ru/article/n/k-voprosu-avtomatizatsii-protsessa-bureniya-neftyanyh-i-gazovyh-skvazhin-vintovymi-zaboynymi-dvigatelyami "
    "(дата обращения: 22.06.2026).",

    # [99]
    "Цуприков А.А., Чередниченко В.Г., Крицкая Л.М. Анализ процесса "
    "разрушения породы долотом при бурении скважин // Политематический "
    "сетевой электронный научный журнал КубГАУ. — 2011. — № 74. — URL: "
    "https://cyberleninka.ru/article/n/analiz-protsessa-razrusheniya-porody-dolotom-pri-burenii-skvazhin "
    "(дата обращения: 22.06.2026).",

    # [100]
    "Базарбаев Н.З.У., Низаматдинов А.З.У., Санетуллаев Е.Е., Адизов Б.З., "
    "Тажимова Г.Р.К. Разработка реагента для буровых растворов, "
    "направленная на сохранение фильтрационных свойств пластов // "
    "Universum: технические науки. — 2025. — Т. 4, № 1 (130). — URL: "
    "https://cyberleninka.ru/article/n/razrabotka-reagenta-dlya-burovyh-rastvorov-napravlennaya-na-sohranenie-filtratsionnyh-svoystv-plastov "
    "(дата обращения: 22.06.2026).",

    # [101]
    "Yazdani M., Payam A.F. A comparative study on material selection of "
    "microelectromechanical systems electrostatic actuators using Ashby, "
    "VIKOR and TOPSIS // Materials &amp; Design. — 2015. — Vol. 65. — P. "
    "328–334.",

    # [102]
    "HeadHunter: аналитика рынка труда [Электронный ресурс]. — URL: "
    "https://stats.hh.ru (дата обращения: 02.06.2026).",

    # [103]
    "Распоряжение Региональной энергетической комиссии Тюменской области, "
    "Ханты-Мансийского автономного округа – Югры, Ямало-Ненецкого "
    "автономного округа от 26.12.2025 № 62 «Об установлении цен (тарифов) "
    "на электрическую энергию для населения и приравненных к нему категорий "
    "потребителей на 2026 год».",

    # [104]
    "Постановление Правительства Российской Федерации от 24.09.2025 № 1466 "
    "«О переносе выходных дней в 2026 году» [Электронный ресурс] // "
    "Официальный интернет-портал правовой информации. — URL: "
    "http://publication.pravo.gov.ru/document/0001202509240023 (дата "
    "обращения: 02.06.2026).",

    # [105]
    "Производственный календарь на 2026 год для пятидневной рабочей недели "
    "[Электронный ресурс] // Справочно-правовая система «КонсультантПлюс». "
    "— URL: "
    "https://www.consultant.ru/law/ref/calendar/proizvodstvennye/2026/ "
    "(дата обращения: 02.06.2026).",

    # [106]
    "Налоговый кодекс Российской Федерации (часть вторая) от 05.08.2000 № "
    "117-ФЗ (ред. от 2025 г.). Ст. 284 «Налоговые ставки», ст. 425 «Тарифы "
    "страховых взносов».",

    # [107]
    "Информационное сообщение Банка России от 24.04.2026 «Банк России "
    "принял решение снизить ключевую ставку на 50 б.п., до 14,50 % годовых» "
    "[Электронный ресурс] // Официальный сайт Центрального банка Российской "
    "Федерации. — URL: "
    "https://www.cbr.ru/press/pr/?file=24042026_133000key.htm (дата "
    "обращения: 02.06.2026).",

    # [108]
    "ГОСТ Р 51901.4-2005. Менеджмент риска. Руководство по применению при "
    "проектировании. — М.: Стандартинформ, 2005.",
]


def build(out_path):
    register_fonts()
    S = styles()
    story = []

    story.append(Paragraph("СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", S["H1"]))
    story.append(p(
        "Список содержит источники, использованные в главах 1–4 настоящего "
        "дипломного проекта. Записи приведены в порядке первого упоминания "
        "в тексте (ГОСТ Р 7.0.5-2008, п. 5.2). Оформление — по ГОСТ 7.1-2003 "
        "«Библиографическая запись» и ГОСТ Р 7.0.5-2008 «Библиографическая "
        "ссылка». Сквозная нумерация по всему документу."))

    for n, text in enumerate(REFS, start=1):
        story.append(Paragraph(f"{n}. {text}", S["RefBody"]))

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=2.5 * cm, rightMargin=1.5 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title="Список использованных источников",
        author="ВКР: многокритериальный выбор параметров бурения")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return Path(out_path)
