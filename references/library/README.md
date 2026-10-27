# Reference library

Built by `references/build_library.py` from every Kandy bibliography: the thesis (Zotero `kandy_pm25/docs/paper/references.json` and the older `references.bib`), Paper 1 (`papers/paper1_information_budget/references/references.bib`), the research guide (`references/theory_guide.bib`) and the supervisor report (`report_extra.bib`), merged by DOI. Re-run the script after adding references; existing PDFs are kept.

- **219 unique works**; **79 PDFs held** as `<citekey>.pdf`; **91 to fetch through the university library** (closed access or no PDF link); **56 without a DOI** (books, reports, datasets, web pages).
- Only legal open-access copies were downloaded (OpenAlex locations: publisher, arXiv, repositories).
- `INDEX.csv`: key, year, authors, title, venue, DOI, which document cites it, PDF file, status.
- `library.bib`: both bibliographies merged, with `file = {<citekey>.pdf}` for Zotero (File > Import, then point the linked-file base directory at this folder).
- The original downloads in `references/papers/` are left as they were; matched ones are copied here.

## Other papers in references/papers/ (not cited in either bibliography, or no DOI on their first pages)

- `1-s2.0-S0021999118307125-am.pdf`
- `162-1-1080-1-10-20090108.pdf`
- `2402.03784v2.pdf`
- `2503.18849v1 (1).pdf`
- `66270f118263b.pdf`
- `airpollutionKandyVilani.pdf`
- `NeurIPS-2024-pinnacle-a-comprehensive-benchmark-of-physics-informed-neural-networks-for-solving-pdes-Paper-Datasets_and_Benchmarks_Track.pdf`
- `PAHpaper2011.pdf`
- `particulate-pollution-spm-pm10-pm2-5-ratio-colombo-atmosphere.pdf`
- `S0012825225002375.htm`

## To fetch through the university library

| key | year | title | DOI |
|---|---|---|---|
| Angstrom1929 | 1929 | On the atmospheric transmission of sun radiation and on dust in the air | 10.2307/519399 |
| Banta1997 | 1997 | Nocturnal cleansing flows in a tributary valley | 10.1016/s1352-2310(96)00359-7 |
| Basagana2012 | 2012 | Effect of the number of measurement sites on land use regression models in estimating loca | 10.1016/j.atmosenv.2012.01.064 |
| Bauer2015 | 2015 | The quiet revolution of numerical weather prediction | 10.1038/nature14956 |
| BolinRodhe1973 | 1973 | A note on the concepts of age distribution and transit time in natural reservoirs | 10.1111/j.2153-3490.1973.tb01594.x |
| BondBergstrom2006 | 2006 | Light absorption by carbonaceous particles: an investigative review | 10.1080/02786820500421521 |
| Bretherton1999 | 1999 | The effective number of spatial degrees of freedom of a time-varying field | 10.1175/1520-0442(1999)012 |
| CAMSforecast | 2024 | CAMS global atmospheric composition forecasts | 10.24381/04a0b097 |
| ChenHoek2020 | 2020 | Long-term exposure to PM and all-cause and cause-specific mortality: a systematic review a | 10.1016/j.envint.2020.105974 |
| ChenLin2022 | 2022 | Exposure assessment of PM2.5 using smart spatial interpolation on regulatory air quality s | 10.1016/j.envpol.2021.118401 |
| Choi2026 | 2026 | Optimal sensor placement in low-cost PM2.5 sensor networks using value of information and  | 10.1088/1748-9326/ae2b89 |
| Cimorelli2005 | 2005 | AERMOD: A Dispersion Model for Industrial Source Applications. Part I: General Model Formu | 10.1175/jam2227.1 |
| ClappJenkin2001 | 2001 | Analysis of the relationship between ambient levels of O3, NO2 and NO as a function of NOx | 10.1016/s1352-2310(01)00378-8 |
| Cooper1969 | 1969 | The absorption of radiation in solar stills | 10.1016/0038-092x(69)90047-4 |
| CopernicusDEM | 2021 | Copernicus Global Digital Elevation Model (GLO-30) | 10.5270/esa-c5d3d65 |
| Davison1997 | 1997 | Bootstrap Methods and their Application | 10.1017/cbo9780511802843 |
| Dharmapriya2024 | 2024 | Atmospheric quality through analysis of dry and wet deposition at selected locations in Ka | 10.1007/s11869-023-01431-z |
| Di2019 | 2019 | An ensemble-based model of PM2.5 concentration across the contiguous United States with hi | 10.1016/j.envint.2019.104909 |
| Didan2021 | 2021 | MODIS/Terra Vegetation Indices 16-Day L3 Global 1km SIN Grid V061 | 10.5067/modis/mod13a2.061 |
| Ding2016BC | 2016 | Enhanced haze pollution by black carbon in megacities in China | 10.1002/2016gl067745 |
| Donahue2006 | 2006 | Coupled partitioning, dilution, and chemical aging of semivolatile organics | 10.1021/es052297c |
| Efron1979 | 1979 | Bootstrap methods: another look at the jackknife | 10.1214/aos/1176344552 |
| Eskridge1997 | 1997 | Separating different scales of motion in time series of meteorological variables | 10.1175/1520-0477(1997)078 |
| Farr2007 | 2007 | The Shuttle Radar Topography Mission | 10.1029/2005rg000183 |
| Field2007 | 2007 | Bootstrapping clustered data | 10.1111/j.1467-9868.2007.00593.x |
| FIRMS_MCD14DL | 2016 | MODIS Collection 6 NRT Hotspot / Active Fire Detections MCD14DL | 10.5067/firms/modis/mcd14dl.nrt.006 |
| Forthofer2014 | 2014 | A comparison of three approaches for simulating fine-scale surface winds in support of wil | 10.1071/wf12089 |
| Friedman2001 | 2001 | Greedy function approximation: A gradient boosting machine | 10.1214/aos/1013203451 |
| Gassmann2000 | 2000 | Air Pollution Potential: Regional Study in Argentina | 10.1007/s002679910029 |
| GelmanLoken2014 | 2014 | The statistical crisis in science | 10.1511/2014.111.460 |
| Giglio2016 | 2016 | The collection 6 MODIS active fire detection algorithm and fire products | 10.1016/j.rse.2016.02.054 |
| Gneiting2007 | 2007 | Probabilistic forecasts, calibration and sharpness | 10.1111/j.1467-9868.2007.00587.x |
| GneitingRaftery2007 | 2007 | Strictly proper scoring rules, prediction, and estimation | 10.1198/016214506000001437 |
| Gorelick2017 | 2017 | Google Earth Engine: Planetary-scale geospatial analysis for everyone | 10.1016/j.rse.2017.06.031 |
| Gressent2020 | 2020 | Data fusion for air quality mapping using low-cost sensor observations: Feasibility and ad | 10.1016/j.envint.2020.105965 |
| Hanel1976 | 1976 | The properties of atmospheric aerosol particles as functions of the relative humidity at t | 10.1016/s0065-2687(08)60142-9 |
| Hansen2013 | 2013 | High-Resolution Global Maps of 21st-Century Forest Cover Change | 10.1126/science.1244693 |
| Hersbach2020 | 2020 | The ERA5 global reanalysis | 10.1002/qj.3803 |
| Hoek2008 | 2008 | A review of land-use regression models to assess spatial variation of outdoor air pollutio | 10.1016/j.atmosenv.2008.05.057 |
| Hopke2016 | 2016 | Review of receptor modeling methods for source apportionment | 10.1080/10962247.2016.1140693 |
| Howard1966 | 1966 | Information Value Theory | 10.1109/tssc.1966.300074 |
| Hudda2013 | 2013 | Models for predicting the ratio of particulate pollutant concentrations inside vehicles to | 10.1021/es401500c |
| Huffman2020 | 2020 | Integrated Multi-satellite Retrievals for the Global Precipitation Measurement (GPM) Missi | 10.1007/978-3-030-24568-9_19 |
| Jimenez2009 | 2009 | Evolution of organic aerosols in the atmosphere | 10.1126/science.1180353 |
| Just2020 | 2020 | Advancing methodologies for applying machine learning and evaluating spatiotemporal models | 10.1016/j.atmosenv.2020.117649 |
| Kalnay1996 | 1996 | The NCEP/NCAR 40-Year Reanalysis Project | 10.1175/1520-0477(1996)077 |
| Kalnay2003 | 2003 | Atmospheric Modeling, Data Assimilation and Predictability | 10.1017/cbo9780511802270 |
| Kanaroglou2005 | 2005 | Establishing an air pollution monitoring network for intra-urban population exposure asses | 10.1016/j.atmosenv.2004.06.049 |
| Keller2021 | 2021 | Description of the NASA GEOS Composition Forecast Modeling System GEOS-CF v1.0 | 10.1029/2020ms002413 |
| Kleinman1994 | 1994 | Low and high NOx tropospheric photochemistry | 10.1029/94jd01028 |
| KoenkerBassett1978 | 1978 | Regression quantiles | 10.2307/1913643 |
| KoppLean2011 | 2011 | A new, lower value of total solar irradiance: evidence and climate significance | 10.1029/2010gl045777 |
| KrollSeinfeld2008 | 2008 | Chemistry of secondary organic aerosol: formation and evolution of low-volatility organics | 10.1016/j.atmosenv.2008.01.003 |
| Kunsch1989 | 1989 | The jackknife and the bootstrap for general stationary observations | 10.1214/aos/1176347265 |
| Lakens2017 | 2017 | Equivalence tests: A practical primer for t tests, correlations, and meta-analyses | 10.1177/1948550617697177 |
| Lakens2018 | 2018 | Equivalence testing for psychological research: A tutorial | 10.1177/2515245918770963 |
| Largeron2016 | 2016 | Persistent inversion dynamics and wintertime PM10 air pollution in Alpine valleys | 10.1016/j.atmosenv.2016.03.045 |
| Lenschow2001 | 2001 | Some ideas about the sources of PM10 | 10.1016/s1352-2310(01)00122-4 |
| Malings2020 | 2020 | Fine particle mass monitoring with low-cost sensors: Corrections and long-term performance | 10.1080/02786826.2019.1623863 |
| Mann1945 | 1945 | Nonparametric tests against trend | 10.2307/1907187 |
| Martin2019 | 2019 | No one knows which city has the highest concentration of fine particulate matter | 10.1016/j.aeaoa.2019.100040 |
| Oke1987 | 1987 | Boundary Layer Climates | 10.4324/9780203407219 |
| Ott1990 | 1990 | A physical explanation of the lognormality of pollutant concentrations | 10.1080/10473289.1990.10466789 |
| Pankow1994 | 1994 | An absorption model of gas/particle partitioning of organic compounds in the atmosphere | 10.1016/1352-2310(94)90093-0 |
| Pekel2016 | 2016 | High-resolution mapping of global surface water and its long-term changes | 10.1038/nature20584 |
| Pesaresi2023 | 2023 | GHS-BUILT-V R2023A - GHS built-up volume grids derived from joint assessment of Sentinel2, | 10.2905/ab2f107a-03cd-47a3-85e5-139d8ec63283 |
| Rao1994 | 1994 | Detecting and tracking changes in ozone air quality | 10.1080/10473289.1994.10467303 |
| Reid2015 | 2015 | Spatiotemporal prediction of fine particulate matter during the 2008 Northern California w | 10.1021/es505846r |
| Ryan2016 | 2016 | A Review of Modern Computational Algorithms for Bayesian Optimal Design | 10.1111/insr.12107 |
| Samrat2025 | 2025 | Observation impact evaluation through data denial experiments in the Met Office global num | 10.1002/qj.5002 |
| Schiavina2023 | 2023 | GHS-POP R2023A - GHS population grid multitemporal (1975-2030) | 10.2905/2ff68a52-5b5b-4a22-8f40-c41da8332cfe |
| SchiavinaSMOD2023 | 2023 | GHS-SMOD R2023A - GHS settlement layers, application of the Degree of Urbanisation methodo | 10.2905/jrc.spx1fdr |
| Schneider2017 | 2017 | Mapping urban air quality in near real-time using observations from low-cost sensors and m | 10.1016/j.envint.2017.05.005 |
| Sen1968 | 1968 | Estimates of the regression coefficient based on Kendall's tau | 10.1080/01621459.1968.10480934 |
| Senarathna2026 | 2026 | Enhancing low-cost PM2.5 air quality monitoring sensors through sensor calibration using r | 10.1007/s10661-026-15623-4 |
| Sherman1978 | 1978 | A mass-consistent model for wind fields over complex terrain | 10.1175/1520-0450(1978)017 |
| Sillman1999 | 1999 | The relation between ozone, NOx and hydrocarbons in urban and polluted rural environments | 10.1016/s1352-2310(98)00345-8 |
| Simpson1951 | 1951 | The Interpretation of Interaction in Contingency Tables | 10.1111/j.2517-6161.1951.tb00088.x |
| Steiger1980 | 1980 | Tests for comparing elements of a correlation matrix | 10.1037/0033-2909.87.2.245 |
| Stein2015 | 2015 | NOAA’s HYSPLIT Atmospheric Transport and Dispersion Modeling System | 10.1175/bams-d-14-00110.1 |
| Stohl1998 | 1998 | Computation, accuracy and applications of trajectories: a review and bibliography | 10.1016/s1352-2310(97)00457-3 |
| Stull1988 | 1988 | An Introduction to Boundary Layer Meteorology | 10.1007/978-94-009-3027-8 |
| Swanson2026 | 2026 | Winter inversions and summer smoke: A season-dependent approach to PM2.5 modeling with low | 10.1016/j.scitotenv.2026.181915 |
| Taylor2001 | 2001 | Summarizing multiple aspects of model performance in a single diagram | 10.1029/2000jd900719 |
| Veefkind2012 | 2012 | TROPOMI on the ESA Sentinel-5 Precursor: a GMES mission for global observations of the atm | 10.1016/j.rse.2011.09.027 |
| Verghese2022 | 2022 | Optimal design of air quality monitoring networks: A systematic review | 10.1007/s00477-022-02187-1 |
| Wang2012LUR | 2012 | Systematic evaluation of land use regression models for NO2 | 10.1021/es204183v |
| Wickramasinghe2011 | 2011 | PM10-bound polycyclic aromatic hydrocarbons: Concentrations, source characterization and e | 10.1016/j.atmosenv.2011.02.032 |
| Winkler1972 | 1972 | A decision-theoretic approach to interval estimation | 10.1080/01621459.1972.10481224 |
| Zanaga2022 | 2022 | ESA WorldCover 10 m 2021 v200 | 10.5281/zenodo.7254221 |
| Zhang2025 | 2025 | Low-Cost Particulate Matter Mass Sensors: Review of the Status, Challenges, and Opportunit | 10.1021/acssensors.4c03293 |

## Without a DOI

| key | year | title | venue |
|---|---|---|---|
| Angelopoulos2023 | 2023 | Conformal Prediction: A Gentle Introduction | Foundations and Trends in Machine Learning |
| ARLTrajError | 2007 | Trajectory error (HYSPLIT workshop documentation) |  |
| Baird2012 | 2012 | Environmental Chemistry | W. H. Freeman |
| Banerjee2014 | 2014 | Hierarchical Modeling and Analysis for Spatial Data | CRC Press |
| BohrenHuffman1983 | 1983 | Absorption and Scattering of Light by Small Particles | Wiley |
| Bruinsma2021 | 2021 | The Gaussian Neural Process |  |
| Burkholder2019 | 2019 | Chemical Kinetics and Photochemical Data for Use in Atmospheric Studies, Evaluation No. 19 |  |
| Carroll2006 | 2006 | Measurement Error in Nonlinear Models: A Modern Perspective | Chapman \& Hall/CRC |
| CEA2026AirShare | 2026 | AirShare: ambient air quality data, Kandy automated monitoring station |  |
| CFR50N |  | Appendix N to Part 50 -- Interpretation of the National Ambient Air Quality Standards for  |  |
| CFR58E | 2024 | Probe and Monitoring Path Siting Criteria for Ambient Air Quality Monitoring |  |
| CNEMC | 2026 | Real-time air quality data, archived by He Qin |  |
| Dayananda2010 | 2010 | Climate of Sri Lanka and the monsoon seasons (Department of Meteorology, Sri Lanka) |  |
| DCS2012Census | 2012 | Census of Population and Housing 2012 |  |
| Dehideniya2018 | 2018 | Optimal Bayesian design for discriminating between models with intractable likelihoods in  | Computational Statistics \& Data Analysis |
| Diggle2010 | 2010 | Geostatistical inference under preferential sampling | Journal of the Royal Statistical Society: Series C |
| Duvall2021 | 2021 | Performance Testing Protocols, Metrics, and Target Values for Fine Particulate Matter Air  |  |
| EDGARv81AP | 2024 | EDGAR v8.1 Global Air Pollutant Emissions (FT2022), PM2.5 gridded 0.1 degree |  |
| EfronTibshirani1993 | 1993 | An Introduction to the Bootstrap | Chapman and Hall |
| Elangasinghe2008 | 2008 | Determination of atmospheric PM10 concentration in Kandy in relation to traffic intensity | Journal of the National Science Foundation of Sri  |
| ENS4222Notes | 2026 | ENS 4222 Atmospheric Chemistry: study notes |  |
| EPA2024AQI | 2024 | Technical Assistance Document for the Reporting of Daily Air Quality -- the Air Quality In |  |
| Gordon2020 | 2020 | Convolutional Conditional Neural Processes | International Conference on Learning Representatio |
| GotwayYoung2002 | 2002 | Combining incompatible spatial data | Journal of the American Statistical Association |
| Harte1988 | 1988 | Consider a Spherical Cow: A Course in Environmental Problem Solving | University Science Books |
| Hinds1999 | 1999 | Aerosol Technology: Properties, Behavior, and Measurement of Airborne Particles | Wiley |
| Holm1979 | 1979 | A simple sequentially rejective multiple test procedure | Scandinavian Journal of Statistics |
| Holzworth1972 | 1972 | Mixing heights, wind speeds, and potential for urban air pollution throughout the contiguo |  |
| Huffman2023 | 2023 | Algorithm Theoretical Basis Document (ATBD) Version 07 for the NASA Global Precipitation M |  |
| Jacob1999 | 1999 | Introduction to Atmospheric Chemistry | Princeton University Press |
| Jayalath2023 | 2023 | Assessment of Transboundary Pollution from Colombo to Kandy on the Atmospheric Deposition  | Sri Lankan Journal of Applied Sciences |
| Ke2017 | 2017 | LightGBM: A Highly Efficient Gradient Boosting Decision Tree | Advances in Neural Information Processing Systems  |
| Leighton1961 | 1961 | Photochemistry of Air Pollution | Academic Press |
| Meadows2008 | 2008 | Thinking in Systems: A Primer | Chelsea Green Publishing |
| NaturalEarth | 2026 | Natural Earth: free vector and raster map data |  |
| Nguyen2022 | 2022 | Transformer Neural Processes: Uncertainty-Aware Meta Learning via Sequence Modeling | International Conference on Machine Learning ({ICM |
| Ntziachristos2000 | 2000 | COPERT III Computer programme to calculate emissions from road transport: Methodology and  |  |
| OpenAQ | 2026 | OpenAQ: open air quality data platform |  |
| OpenStreetMap | 2026 | OpenStreetMap |  |
| Pedregosa2011 | 2011 | Scikit-learn: Machine Learning in Python | Journal of Machine Learning Research |
| Prahl2024miepython | 2024 | miepython: Mie scattering of light by a sphere (Python package, version 2.5.5) |  |
| Premasiri_NBRO_Colombo |  | Particulate pollution and ratio of SPM:PM10:PM2.5 in Colombo atmosphere |  |
| Prokhorenkova2018 | 2018 | CatBoost: unbiased boosting with categorical features | Advances in Neural Information Processing Systems  |
| PurpleAir | 2026 | PurpleAir sensor data |  |
| Romano2019 | 2019 | Conformalized Quantile Regression | Advances in Neural Information Processing Systems  |
| SeinfeldPandis2016 | 2016 | Atmospheric Chemistry and Physics: From Air Pollution to Climate Change | Wiley |
| Senarathna2024 | 2024 | PM2.5 air pollution trends and patterns in Kandy, Sri Lanka | Ceylon Journal of Science |
| Sprenger2021 | 2021 | Simpson's Paradox | The Stanford Encyclopedia of Philosophy (Summer 20 |
| SriLankaGazette2008 | 2008 | National Environmental (Ambient Air Quality) Regulations, 2008: amendment of the Schedule  |  |
| Vovk2005 | 2005 | Algorithmic Learning in a Random World | Springer |
| WallaceHobbs2006 | 2006 | Atmospheric Science: An Introductory Survey | Academic Press |
| Whiteman2000 | 2000 | Mountain Meteorology: Fundamentals and Applications | Oxford University Press |
| WHO2021 | 2021 | WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen di |  |
| WHO2021AQG | 2021 | WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen di |  |
| Wilks2011 | 2011 | Statistical Methods in the Atmospheric Sciences | Academic Press |
| WorldBank2020KMTT | 2020 | Project Information Document: Kandy Multimodal Transport Terminal Development Project (P17 |  |
