"""Place-name gazetteer used to put headlines on the map.

Each line: canonical name | comma-separated aliases (incl. demonyms) | lat | lon | country
Cities resolve to a precise point; countries resolve to a representative
centroid. Matching is whole-word and case-sensitive on the first letter, so
"Turkey" the country is matched but "turkey" the bird is not.
"""

COUNTRIES = """
Afghanistan|Afghan,Afghans,Taliban|33.9|67.7|Afghanistan
Albania|Albanian|41.15|20.17|Albania
Algeria|Algerian|28.03|1.66|Algeria
Angola|Angolan|-11.2|17.87|Angola
Argentina|Argentine,Argentinian|-38.4|-63.6|Argentina
Armenia|Armenian|40.07|45.04|Armenia
Australia|Australian,Australians|-25.3|133.8|Australia
Austria|Austrian|47.5|14.55|Austria
Azerbaijan|Azerbaijani,Azeri|40.14|47.58|Azerbaijan
Bahrain|Bahraini|26.07|50.56|Bahrain
Bangladesh|Bangladeshi|23.68|90.36|Bangladesh
Belarus|Belarusian|53.71|27.95|Belarus
Belgium|Belgian|50.5|4.47|Belgium
Benin|Beninese|9.31|2.32|Benin
Bhutan|Bhutanese|27.51|90.43|Bhutan
Bolivia|Bolivian|-16.29|-63.59|Bolivia
Bosnia and Herzegovina|Bosnia,Bosnian|43.92|17.68|Bosnia and Herzegovina
Botswana|Botswanan|-22.33|24.68|Botswana
Brazil|Brazilian,Brazilians|-14.24|-51.93|Brazil
Brunei|Bruneian|4.54|114.73|Brunei
Bulgaria|Bulgarian|42.73|25.49|Bulgaria
Burkina Faso|Burkinabe|12.24|-1.56|Burkina Faso
Burundi|Burundian|-3.37|29.92|Burundi
Cambodia|Cambodian|12.57|104.99|Cambodia
Cameroon|Cameroonian|7.37|12.35|Cameroon
Canada|Canadian,Canadians|56.13|-106.35|Canada
Central African Republic||6.61|20.94|Central African Republic
Chad|Chadian|15.45|18.73|Chad
Chile|Chilean|-35.68|-71.54|Chile
China|Chinese,Beijing's|35.86|104.2|China
Colombia|Colombian|4.57|-74.3|Colombia
Congo|Republic of Congo,Congo-Brazzaville|-0.23|15.83|Congo
Costa Rica|Costa Rican|9.75|-83.75|Costa Rica
Croatia|Croatian|45.1|15.2|Croatia
Cuba|Cuban|21.52|-77.78|Cuba
Cyprus|Cypriot|35.13|33.43|Cyprus
Czech Republic|Czechia,Czech|49.82|15.47|Czech Republic
Democratic Republic of Congo|DR Congo,DRC,Congolese|-4.04|21.76|DR Congo
Denmark|Danish|56.26|9.5|Denmark
Djibouti|Djiboutian|11.83|42.59|Djibouti
Dominican Republic|Dominican|18.74|-70.16|Dominican Republic
Ecuador|Ecuadorian|-1.83|-78.18|Ecuador
Egypt|Egyptian,Egyptians|26.82|30.8|Egypt
El Salvador|Salvadoran|13.79|-88.9|El Salvador
Eritrea|Eritrean|15.18|39.78|Eritrea
Estonia|Estonian|58.6|25.01|Estonia
Ethiopia|Ethiopian|9.15|40.49|Ethiopia
Fiji|Fijian|-17.71|178.07|Fiji
Finland|Finnish|61.92|25.75|Finland
France|French|46.23|2.21|France
Gabon|Gabonese|-0.8|11.61|Gabon
Gambia|Gambian|13.44|-15.31|Gambia
Georgia|Georgian|42.32|43.36|Georgia
Germany|German,Germans|51.17|10.45|Germany
Ghana|Ghanaian|7.95|-1.02|Ghana
Greece|Greek|39.07|21.82|Greece
Greenland|Greenlandic|71.71|-42.6|Greenland
Guatemala|Guatemalan|15.78|-90.23|Guatemala
Guinea|Guinean|9.95|-9.7|Guinea
Haiti|Haitian|18.97|-72.29|Haiti
Honduras|Honduran|15.2|-86.24|Honduras
Hong Kong||22.32|114.17|China
Hungary|Hungarian|47.16|19.5|Hungary
Iceland|Icelandic|64.96|-19.02|Iceland
India|Indian,Indians|20.59|78.96|India
Indonesia|Indonesian|-0.79|113.92|Indonesia
Iran|Iranian,Iranians,Tehran's|32.43|53.69|Iran
Iraq|Iraqi,Iraqis|33.22|43.68|Iraq
Ireland|Irish|53.41|-8.24|Ireland
Israel|Israeli,Israelis,IDF|31.05|34.85|Israel
Italy|Italian,Italians|41.87|12.57|Italy
Ivory Coast|Côte d'Ivoire,Ivorian|7.54|-5.55|Ivory Coast
Jamaica|Jamaican|18.11|-77.3|Jamaica
Japan|Japanese|36.2|138.25|Japan
Jordan|Jordanian|30.59|36.24|Jordan
Kazakhstan|Kazakh|48.02|66.92|Kazakhstan
Kenya|Kenyan,Kenyans|-0.02|37.91|Kenya
Kosovo|Kosovan|42.6|20.9|Kosovo
Kuwait|Kuwaiti|29.31|47.48|Kuwait
Kyrgyzstan|Kyrgyz|41.2|74.77|Kyrgyzstan
Laos|Lao,Laotian|19.86|102.5|Laos
Latvia|Latvian|56.88|24.6|Latvia
Lebanon|Lebanese,Hezbollah|33.85|35.86|Lebanon
Liberia|Liberian|6.43|-9.43|Liberia
Libya|Libyan|26.34|17.23|Libya
Lithuania|Lithuanian|55.17|23.88|Lithuania
Luxembourg||49.82|6.13|Luxembourg
Madagascar|Malagasy|-18.77|46.87|Madagascar
Malawi|Malawian|-13.25|34.3|Malawi
Malaysia|Malaysian|4.21|101.98|Malaysia
Maldives|Maldivian|3.2|73.22|Maldives
Mali|Malian|17.57|-4.0|Mali
Malta|Maltese|35.94|14.38|Malta
Mauritania|Mauritanian|21.01|-10.94|Mauritania
Mauritius|Mauritian|-20.35|57.55|Mauritius
Mexico|Mexican,Mexicans|23.63|-102.55|Mexico
Moldova|Moldovan|47.41|28.37|Moldova
Mongolia|Mongolian|46.86|103.85|Mongolia
Montenegro|Montenegrin|42.71|19.37|Montenegro
Morocco|Moroccan|31.79|-7.09|Morocco
Mozambique|Mozambican|-18.67|35.53|Mozambique
Myanmar|Burma,Burmese|21.91|95.96|Myanmar
Namibia|Namibian|-22.96|18.49|Namibia
Nepal|Nepali,Nepalese|28.39|84.12|Nepal
Netherlands|Dutch,Holland|52.13|5.29|Netherlands
New Zealand|New Zealander|-40.9|174.89|New Zealand
Nicaragua|Nicaraguan|12.87|-85.21|Nicaragua
Niger|Nigerien|17.61|8.08|Niger
Nigeria|Nigerian,Nigerians|9.08|8.68|Nigeria
North Korea|Pyongyang's,North Korean|40.34|127.51|North Korea
North Macedonia|Macedonian|41.61|21.75|North Macedonia
Norway|Norwegian|60.47|8.47|Norway
Oman|Omani|21.51|55.92|Oman
Pakistan|Pakistani,Pakistanis|30.38|69.35|Pakistan
Palestine|Palestinian,Palestinians,Hamas|31.95|35.23|Palestine
Panama|Panamanian|8.54|-80.78|Panama
Papua New Guinea||-6.31|143.96|Papua New Guinea
Paraguay|Paraguayan|-23.44|-58.44|Paraguay
Peru|Peruvian|-9.19|-75.02|Peru
Philippines|Filipino,Philippine|12.88|121.77|Philippines
Poland|Polish|51.92|19.15|Poland
Portugal|Portuguese|39.4|-8.22|Portugal
Puerto Rico|Puerto Rican|18.22|-66.59|United States
Qatar|Qatari|25.35|51.18|Qatar
Romania|Romanian|45.94|24.97|Romania
Russia|Russian,Russians,Kremlin|61.52|105.32|Russia
Rwanda|Rwandan|-1.94|29.87|Rwanda
Saudi Arabia|Saudi,Saudis|23.89|45.08|Saudi Arabia
Senegal|Senegalese|14.5|-14.45|Senegal
Serbia|Serbian|44.02|21.01|Serbia
Sierra Leone||8.46|-11.78|Sierra Leone
Singapore|Singaporean|1.35|103.82|Singapore
Slovakia|Slovak|48.67|19.7|Slovakia
Slovenia|Slovenian|46.15|14.99|Slovenia
Somalia|Somali,Al-Shabab|5.15|46.2|Somalia
South Africa|South African|-30.56|22.94|South Africa
South Korea|South Korean,Korean|35.91|127.77|South Korea
South Sudan|South Sudanese|6.88|31.31|South Sudan
Spain|Spanish|40.46|-3.75|Spain
Sri Lanka|Sri Lankan|7.87|80.77|Sri Lanka
Sudan|Sudanese,RSF|12.86|30.22|Sudan
Sweden|Swedish|60.13|18.64|Sweden
Switzerland|Swiss|46.82|8.23|Switzerland
Syria|Syrian,Syrians|34.8|38.99|Syria
Taiwan|Taiwanese|23.7|120.96|Taiwan
Tajikistan|Tajik|38.86|71.28|Tajikistan
Tanzania|Tanzanian|-6.37|34.89|Tanzania
Thailand|Thai|15.87|100.99|Thailand
Togo|Togolese|8.62|0.82|Togo
Tunisia|Tunisian|33.89|9.54|Tunisia
Turkey|Türkiye,Turkish|38.96|35.24|Turkey
Turkmenistan|Turkmen|38.97|59.56|Turkmenistan
Uganda|Ugandan|1.37|32.29|Uganda
Ukraine|Ukrainian,Ukrainians|48.38|31.17|Ukraine
United Arab Emirates|UAE,Emirati|23.42|53.85|United Arab Emirates
United Kingdom|UK,Britain,British,England,Scotland,Scottish,Wales,Welsh|54.0|-2.5|United Kingdom
United States|US,USA,U.S.,America,American,Americans,Pentagon,White House,Congress,Washington|39.8|-98.6|United States
Uruguay|Uruguayan|-32.52|-55.77|Uruguay
Uzbekistan|Uzbek|41.38|64.59|Uzbekistan
Venezuela|Venezuelan,Venezuelans|6.42|-66.59|Venezuela
Vietnam|Vietnamese|14.06|108.28|Vietnam
Yemen|Yemeni,Houthi,Houthis|15.55|48.52|Yemen
Zambia|Zambian|-13.13|27.85|Zambia
Zimbabwe|Zimbabwean|-19.02|29.15|Zimbabwe
Antarctica|Antarctic|-75.0|0.0|Antarctica
Arctic||78.0|15.0|Arctic
"""

CITIES = """
Kabul||34.53|69.17|Afghanistan
Buenos Aires||-34.6|-58.38|Argentina
Sydney||-33.87|151.21|Australia
Melbourne||-37.81|144.96|Australia
Canberra||-35.28|149.13|Australia
Brisbane||-27.47|153.03|Australia
Perth||-31.95|115.86|Australia
Vienna||48.21|16.37|Austria
Dhaka||23.81|90.41|Bangladesh
Minsk||53.9|27.57|Belarus
Brussels||50.85|4.35|Belgium
São Paulo|Sao Paulo|-23.55|-46.63|Brazil
Rio de Janeiro||-22.91|-43.17|Brazil
Brasília|Brasilia|-15.79|-47.88|Brazil
Toronto||43.65|-79.38|Canada
Ottawa||45.42|-75.7|Canada
Vancouver||49.28|-123.12|Canada
Montreal||45.5|-73.57|Canada
Santiago||-33.45|-70.67|Chile
Beijing||39.9|116.4|China
Shanghai||31.23|121.47|China
Shenzhen|Huawei,Tencent,BYD|22.54|114.06|China
Guangzhou||23.13|113.26|China
Wuhan||30.59|114.31|China
Xinjiang|Uyghur,Uyghurs|41.75|86.15|China
Tibet|Tibetan|29.65|91.1|China
Bogotá|Bogota|4.71|-74.07|Colombia
Kinshasa||-4.44|15.27|DR Congo
Goma||-1.68|29.22|DR Congo
Havana||23.11|-82.37|Cuba
Prague||50.08|14.44|Czech Republic
Copenhagen||55.68|12.57|Denmark
Cairo||30.04|31.24|Egypt
Addis Ababa||9.03|38.74|Ethiopia
Tigray||14.03|38.32|Ethiopia
Helsinki||60.17|24.94|Finland
Paris||48.86|2.35|France
Marseille||43.3|5.37|France
Tbilisi||41.72|44.79|Georgia
Berlin||52.52|13.41|Germany
Munich||48.14|11.58|Germany
Frankfurt||50.11|8.68|Germany
Hamburg||53.55|9.99|Germany
Accra||5.6|-0.19|Ghana
Athens||37.98|23.73|Greece
Port-au-Prince||18.59|-72.31|Haiti
Budapest||47.5|19.04|Hungary
New Delhi|Delhi|28.61|77.21|India
Mumbai||19.08|72.88|India
Bangalore|Bengaluru|12.97|77.59|India
Kolkata||22.57|88.36|India
Chennai||13.08|80.27|India
Kashmir||34.08|74.8|India
Manipur||24.66|93.91|India
Jakarta||-6.21|106.85|Indonesia
Bali||-8.34|115.09|Indonesia
Tehran||35.69|51.39|Iran
Baghdad||33.31|44.36|Iraq
Mosul||36.34|43.13|Iraq
Erbil||36.19|44.01|Iraq
Dublin||53.35|-6.26|Ireland
Belfast|Northern Ireland|54.6|-5.93|United Kingdom
Jerusalem||31.77|35.21|Israel
Tel Aviv||32.09|34.78|Israel
Gaza|Gazan,Gazans,Rafah,Khan Younis|31.5|34.47|Palestine
West Bank|Ramallah,Jenin,Hebron,Nablus|31.95|35.2|Palestine
Rome||41.9|12.5|Italy
Milan||45.46|9.19|Italy
Vatican|Pope|41.9|12.45|Vatican City
Tokyo||35.68|139.69|Japan
Osaka||34.69|135.5|Japan
Okinawa||26.21|127.68|Japan
Amman||31.95|35.93|Jordan
Almaty||43.22|76.85|Kazakhstan
Nairobi||-1.29|36.82|Kenya
Beirut||33.89|35.5|Lebanon
Tripoli||32.89|13.19|Libya
Kuala Lumpur||3.14|101.69|Malaysia
Bamako||12.64|-8.0|Mali
Mexico City||19.43|-99.13|Mexico
Tijuana||32.51|-117.04|Mexico
Rabat||34.02|-6.83|Morocco
Yangon||16.87|96.2|Myanmar
Kathmandu||27.72|85.32|Nepal
Amsterdam||52.37|4.9|Netherlands
The Hague||52.07|4.3|Netherlands
Auckland||-36.85|174.76|New Zealand
Wellington||-41.29|174.78|New Zealand
Lagos||6.52|3.38|Nigeria
Abuja||9.08|7.4|Nigeria
Pyongyang||39.04|125.76|North Korea
Oslo||59.91|10.75|Norway
Islamabad||33.68|73.05|Pakistan
Karachi||24.86|67.0|Pakistan
Lahore||31.55|74.34|Pakistan
Balochistan||28.49|65.1|Pakistan
Lima||-12.05|-77.04|Peru
Manila||14.6|120.98|Philippines
Warsaw||52.23|21.01|Poland
Lisbon||38.72|-9.14|Portugal
Doha||25.29|51.53|Qatar
Bucharest||44.43|26.1|Romania
Moscow||55.76|37.62|Russia
St Petersburg|Saint Petersburg|59.93|30.34|Russia
Siberia||60.0|90.0|Russia
Riyadh||24.71|46.68|Saudi Arabia
Jeddah||21.49|39.19|Saudi Arabia
Mecca||21.39|39.86|Saudi Arabia
Dakar||14.72|-17.47|Senegal
Belgrade||44.79|20.45|Serbia
Mogadishu||2.05|45.32|Somalia
Johannesburg||-26.2|28.05|South Africa
Cape Town||-33.92|18.42|South Africa
Seoul|Samsung,Hyundai|37.57|126.98|South Korea
Juba||4.85|31.58|South Sudan
Madrid||40.42|-3.7|Spain
Barcelona|Catalonia|41.39|2.17|Spain
Khartoum||15.5|32.56|Sudan
Darfur|El Fasher|13.5|24.0|Sudan
Stockholm||59.33|18.07|Sweden
Geneva||46.2|6.14|Switzerland
Zurich||47.38|8.54|Switzerland
Davos||46.8|9.84|Switzerland
Damascus||33.51|36.29|Syria
Aleppo||36.2|37.13|Syria
Idlib||35.93|36.63|Syria
Taipei|TSMC,Foxconn|25.03|121.57|Taiwan
Bangkok||13.76|100.5|Thailand
Istanbul||41.01|28.98|Turkey
Ankara||39.93|32.86|Turkey
Kampala||0.35|32.58|Uganda
Kyiv|Kiev|50.45|30.52|Ukraine
Kharkiv||49.99|36.23|Ukraine
Odesa|Odessa|46.48|30.72|Ukraine
Zaporizhzhia||47.84|35.14|Ukraine
Donetsk|Donbas|48.0|37.8|Ukraine
Kherson||46.64|32.62|Ukraine
Crimea||45.3|34.4|Ukraine
Dubai||25.2|55.27|United Arab Emirates
Abu Dhabi||24.45|54.38|United Arab Emirates
London||51.51|-0.13|United Kingdom
Manchester||53.48|-2.24|United Kingdom
Birmingham||52.49|-1.89|United Kingdom
Edinburgh||55.95|-3.19|United Kingdom
Glasgow||55.86|-4.25|United Kingdom
Cardiff||51.48|-3.18|United Kingdom
Westminster|Downing Street|51.5|-0.13|United Kingdom
New York|NYC,Wall Street,Manhattan,Brooklyn|40.71|-74.01|United States
Los Angeles||34.05|-118.24|United States
San Francisco|Bay Area,OpenAI,Anthropic,Salesforce,Uber,Airbnb|37.77|-122.42|United States
Silicon Valley|San Jose,Palo Alto,Apple,Google,Alphabet,Nvidia,Meta,Intel,Netflix|37.39|-122.08|United States
Seattle|Microsoft|47.61|-122.33|United States
Chicago||41.88|-87.63|United States
Boston||42.36|-71.06|United States
Miami||25.76|-80.19|United States
Houston||29.76|-95.37|United States
Dallas||32.78|-96.8|United States
Austin|Tesla|30.27|-97.74|United States
Atlanta||33.75|-84.39|United States
Denver||39.74|-104.99|United States
Phoenix||33.45|-112.07|United States
Las Vegas||36.17|-115.14|United States
Detroit||42.33|-83.05|United States
Philadelphia||39.95|-75.17|United States
New Orleans||29.95|-90.07|United States
Minneapolis||44.98|-93.27|United States
Washington DC|Washington D.C.,Capitol Hill,White House,Pentagon,Congress,Supreme Court|38.9|-77.04|United States
California|Californian|36.78|-119.42|United States
Texas|Texan|31.0|-100.0|United States
Florida||27.66|-81.52|United States
Alaska||64.2|-149.49|United States
Hawaii|Honolulu|19.9|-155.58|United States
Caracas||10.48|-66.9|Venezuela
Hanoi||21.03|105.85|Vietnam
Ho Chi Minh City|Saigon|10.82|106.63|Vietnam
Sanaa|Sana'a|15.37|44.19|Yemen
Aden||12.79|45.03|Yemen
Red Sea||20.0|38.5|Red Sea
Strait of Hormuz|Hormuz|26.57|56.25|Iran
South China Sea||12.0|113.0|South China Sea
Panama Canal||9.08|-79.68|Panama
"""

# Regional fallbacks used when a feed is region-specific but no place matched.
REGIONS = {
    "africa": ("Africa", 2.0, 21.0),
    "asia": ("Asia", 30.0, 100.0),
    "europe": ("Europe", 50.0, 12.0),
    "latin_america": ("Latin America", -10.0, -60.0),
    "middle_east": ("Middle East", 29.0, 42.0),
    "us_canada": ("United States", 39.8, -98.6),
    "uk": ("United Kingdom", 54.0, -2.5),
    "silicon_valley": ("Silicon Valley", 37.39, -122.08),
}


def _parse(block, kind):
    out = []
    for line in block.strip().splitlines():
        name, aliases, lat, lon, country = line.split("|")
        names = [name] + [a.strip() for a in aliases.split(",") if a.strip()]
        out.append({
            "name": name,
            "names": names,
            "lat": float(lat),
            "lon": float(lon),
            "country": country,
            "kind": kind,
        })
    return out


PLACES = _parse(CITIES, "city") + _parse(COUNTRIES, "country")
