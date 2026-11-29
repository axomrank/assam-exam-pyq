"""Fine-grained themes and named entities for History, Geography and Polity.
Adds columns to dataset/assam_pyq.sqlite (theme_group, theme, entities) and writes dataset/analysis/deepdive.json"""
import re, json, sqlite3, collections
import pandas as pd

B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'
DB = B + 'dataset/assam_pyq.sqlite'

# subject | theme group | theme | regex  (first match wins within a subject, so specific themes come first)
RULES = r"""
History|Ahom kingdom|Sukapha and the founding|sukapha|siu-ka-pha|charaideo|1228
History|Ahom kingdom|Saraighat and Mughal wars|saraighat|lachit|alaboi|mir jumla|ram singh|itakhuli
History|Ahom kingdom|Rudra Singha and Siva Singha|rudra singha|siva singha|phuleswari|pramatheswari|rang ghar|talatal|kareng ghar|sivasagar tank|joysagar
History|Ahom kingdom|Moamoria rebellion and decline|moamoria|mayamara|purnananda|burmese invasion|manipuri invasion|man invasion|chandrakanta singha|badan chandra
History|Ahom kingdom|Ahom kings and administration|buranji|haliram|swargadeo|ahom|paik|khel|buragohain|borgohain|borphukan|barphukan|gadadhar|rajeswar|pratap singha|suhungmung|dihingia|momai tamuli|kirti chandra|gadapani|jaymati|joymoti|rajeswar|lakshmi singha|gaurinath|jogeswar
History|Koch and other kingdoms|Koch kingdom|koch|naranarayan|nara narayan|chilarai|biswa singha|bishwa singha|cooch behar
History|Koch and other kingdoms|Chutiya, Kachari and Jaintia kingdoms|chutiya|sutiya|kachari|dimasa kingdom|jaintia|khaspur|maibong|sadiya|bhuyan|baro-bhuyan|tripura kingdom|kamata|kamatapur|kamrupnagar|khen
History|Ancient Assam|Kamarupa dynasties|kamarupa|varman|bhaskar|pushyavarman|salastambha|pala dynasty of kamarupa|brahmapala|ratnapala|dharmapala|pragjyotisha|naraka|bhagadatta|banasura|hiuen|xuanzang|nidhanpur|umachal|kalika purana|yogini tantra|copper plate|inscription|grant\b
History|Neo-Vaishnavism|Sankardev and the Bhakti movement|sankardev|sankaradeva|sankardeva|madhavdev|madhavadeva|damodardev|satra|namghar|borgeet|bhaona|ankiya|kirtan ghosha|ek sharan|vaishnav
History|Colonial Assam|British annexation and colonial rule|yandabo|annex|david scott|jenkins|purandar singha|east india company|tea plantation|chah|assam company|1826|1874|chief commissioner|line system|immigration|bengal-assam|eastern bengal and assam
History|Freedom struggle in Assam|Assam's freedom fighters|maniram|piyali|gomdhar|kanaklata|kushal konwar|bhogeswari|gopinath bordoloi|tarun ram phukan|nabin chandra bardoloi|chandranath sharma|jyoti prasad|tilak hazarika|mukunda kakati|ambikagiri|kamala miri|omeo kumar|bishnu rabha|phulaguri|patharughat|1861|1894|raij mel|u tirot singh|tirot sing|sambhudhan|haipou|rani gaidinliu|gaidinliu|matmora
History|Modern India|Revolt of 1857|1857|sepoy|mangal pandey|rani lakshmibai|tantia tope|bahadur shah|kunwar singh|nana saheb
History|Modern India|Gandhian movements|gandhi|non-cooperation|non cooperation|civil disobedience|salt|dandi|quit india|khilafat|champaran|kheda|satyagraha|chauri chaura|round table|poona pact
History|Modern India|Congress, partition and revolutionaries|indian national congress|\binc\b|a\.?\s?o\.?\s?hume|moderate|extremist|partition of bengal|swadeshi|muslim league|lucknow pact|home rule|surat split|bhagat singh|chandra shekhar azad|subhas|bose|\bina\b|azad hind|ghadar|kakori|tilak|gokhale|passive resistance|india wins freedom|maulana azad|naoroji|lala lajpat|bipin chandra pal|jallianwala|rowlatt|simon commission|nehru report|cabinet mission|mountbatten|independence act|cripps|wavell
History|Modern India|Governors-General and British policy|governor[- ]general|viceroy|dalhousie|wellesley|cornwallis|bentinck|curzon|ripon|lytton|warren hastings|subsidiary alliance|doctrine of lapse|permanent settlement|regulating act|pitt's india|charter act|government of india act|morley|montagu|ilbert
History|Modern India|Social and religious reform|raja ram mohan|ram mohan roy|brahmo|arya samaj|dayanand|vivekananda|ramakrishna|vidyasagar|jyotiba|phule|sati|widow remarriage|aligarh|syed ahmad|theosophical|annie besant|young bengal
History|Medieval India|Delhi Sultanate|sultanate|slave dynasty|qutub|aibak|iltutmish|razia|balban|khilji|alauddin|tughlaq|lodi|sayyid|gol gumbaz|gol gumbad|adil shah|qutub minar
History|Medieval India|Mughals|mughal|babur|humayun|akbar|jahangir|shah jahan|aurangzeb|sher shah|panipat|din-i-ilahi|mansabdar|fatehpur|taj mahal
History|Medieval India|Vijayanagara, Marathas and regional powers|vijayanagar|krishnadeva|bahmani|maratha|shivaji|peshwa|rajput|chola|chalukya|pallava|rashtrakuta|sikh|guru nanak|ranjit singh|bhakti|sufi|kabir|chaitanya|mirabai
History|Ancient India|Indus Valley|harappa|indus|mohenjo|lothal|kalibangan|dholavira|harappan
History|Ancient India|Vedic age|vedic|veda|rigveda|rig veda|upanishad|aryan|sabha|samiti|varna
History|Ancient India|Buddhism and Jainism|buddha|buddhis|jain|mahavira|tirthankar|tripitaka|bodh gaya|sarnath
History|Ancient India|Mauryas, Guptas and others|maurya|ashoka|asoka|chandragupta|kautilya|arthashastra|megasthenes|gupta|samudragupta|kalidasa|harsha|kushan|kanishka|satavahana|sangam|mahajanapada|magadha|alexander|fa-hien|fa hien
History|World History|World history|french revolution|american revolution|russian revolution|world war|napoleon|renaissance|industrial revolution|hitler|lenin|united nations was|league of nations|cold war
Geography|Assam Geography|Rivers and wetlands of Assam|brahmaputra|barak|subansiri|manas river|dhansiri|jia bharali|kopili|lohit|dibang|siang|beki|pagladiya|deepor|dipor|chandubi|son beel|majuli|beel|wetland|tributar
Geography|Assam Geography|Protected areas of Assam|kaziranga|manas|nameri|orang|dibru|saikhowa|pobitora|pabitora|nambor|gibbon|hoollongapar|dehing patkai|raimona|sikhna jhwlao|national park|wildlife sanctuary|tiger reserve|biosphere|one-horned|rhino|ramsar
Geography|Assam Geography|Districts, towns and boundaries of Assam|district|administrative division|division of assam|guwahati|dibrugarh|jorhat|tezpur|silchar|nagaon|tinsukia|sivasagar|goalpara|dhubri|kokrajhar|barpeta|bongaigaon|karimganj|hailakandi|diphu|haflong|dima hasao|karbi anglong|lakhimpur|dhemaji|golaghat|nalbari|kamrup|darrang|udalguri|sonitpur|biswanath|charaideo|hojai|morigaon|majuli district|bajali|tamulpur|btr|bodoland
Geography|Assam Geography|Resources and industry of Assam|digboi|oil\b|oilfield|refiner|numaligarh|bongaigaon refinery|tea\b|tea garden|coal|margherita|natural gas|petroleum|silk|muga|eri silk|pat silk|bamboo|paper mill|jagiroad|hydro|power project|fertilizer|namrup|limestone
Geography|North-East India|North-East states|arunachal|nagaland|manipur|mizoram|meghalaya|tripura|sikkim|north[- ]east|northeast|seven sisters|siliguri|chicken'?s neck|loktak|cherrapunji|mawsynram|shillong|itanagar|kohima|aizawl|imphal|agartala|gangtok
Geography|Indian Geography|Indian rivers and physiography|ganga|yamuna|godavari|krishna|kaveri|cauvery|narmada|tapi|mahanadi|indus|sutlej|chenab|jhelum|beas|ravi|himalaya|western ghats|eastern ghats|vindhya|satpura|aravalli|deccan|thar|plateau|peninsular|pass\b|peak|glacier|delta|estuar
Geography|Indian Geography|Indian climate, soils and agriculture|monsoon|rainfall|soil|black soil|alluvial|laterite|kharif|rabi|zaid|crop|irrigation|green revolution|forest cover|mangrove|vegetation
Geography|Indian Geography|Indian states, cities and resources|state of india|capital|census|population|literacy|sex ratio|mineral|iron ore|bauxite|mica|manganese|uranium|thorium|port|railway zone|national highway|steel plant|nuclear power|dam\b|reservoir|coastline|coastal|bhakra|union territor|multipurpose project
Geography|Physical Geography|Earth, universe and atmosphere|solar system|planet|sun|moon|earth|latitude|longitude|equator|tropic|meridian|time zone|atmosphere|troposphere|stratosphere|ozone|ionosphere|eclipse|orbit|rotation|revolution of the earth|satellite
Geography|Physical Geography|Landforms, rocks and oceans|rock|igneous|sedimentary|metamorphic|volcan|earthquake|plate|fold|fault|erosion|weathering|landform|ocean current|tide|salinity|cyclone|jet stream|trade wind|westerl|humidity|cloud|pressure belt
Geography|World Geography|World countries, straits and features|strait|canal|continent|desert|sahara|amazon|nile|mississippi|andes|alps|rocky|great lakes|country|capital of|border|boundary|currency|arctic|antarctic|polar|line\b|mcmahon|durand|radcliffe|island|gulf|sea\b|ocean
Polity|Constitution|Preamble, making and sources|preamble|constituent assembly|drafting committee|ambedkar|borrowed|sovereign|socialist|secular|objective resolution|26 november|26 january|1949|1950|salient feature|federal|unitary|union list|state list|concurrent list|human rights|schedule|part [ivx]+\b
Polity|Constitution|Fundamental Rights, DPSP and Duties|fundamental right|right to equality|right to freedom|article 1[4-9]\b|article 2[0-9]\b|article 3[0-2]\b|writ|habeas|mandamus|certiorari|quo warranto|prohibition|directive principle|dpsp|fundamental dut|uniform civil|51a|untouchab|right to education|21a
Polity|Constitution|Amendments and emergency|amendment|amend|basic structure|kesavananda|article 368|emergency|article 35[2-9]|article 360|president's rule
Polity|Union government|President and Vice-President|president|vice[- ]president|impeach|pardon|ordinance|electoral college
Polity|Union government|Parliament and legislature|parliament|lok sabha|rajya sabha|speaker|money bill|joint sitting|zero hour|question hour|quorum|legislat|bill\b|anti-defection|tenth schedule|member of parliament|session
Polity|Union government|Prime Minister and executive|prime minister|council of ministers|cabinet|attorney general|solicitor
Polity|Judiciary|Supreme Court and High Courts|supreme court|high court|judge|chief justice|judicial review|pil\b|public interest|collegium|tribunal|lok adalat|original jurisdiction|appellate
Polity|Bodies|Election Commission and elections|election commission|election|electoral|voter|evm|delimitation|representation of the people|nota|model code
Polity|Bodies|CAG, Finance Commission and other bodies|comptroller|cag\b|finance commission|upsc|public service commission|niti aayog|planning commission|national human rights|nhrc|cvc|cbi|lokpal|lokayukta|information commission|national commission|gst council|inter-state council|zonal council
Polity|States and local|States, governors and Assam|governor|chief minister|state legislat|legislative council|vidhan|assam legislat|dispur|sixth schedule|autonomous council|btc|bodoland territorial|karbi anglong autonomous|accord|assam accord|nrc|citizenship|article 371|inner line
Polity|States and local|Panchayati Raj and municipalities|panchayat|73rd|74th|gram sabha|municipal|zila parishad|anchalik|local self|balwant rai|ashok mehta
Polity|Laws and schemes|Acts, rights and schemes|act,? \d{4}|right to information|rti|pocso|consumer protection|dowry|domestic violence|scheduled caste|scheduled tribe|sc/st|juvenile|it act|scheme|yojana|mission|abhiyan|five[- ]year plan|make in india|gati shakti|viksit bharat|orunodoi|mgnrega|nrega|aadhaar
Polity|International relations|International organisations and relations|united nations|\bun\b|unesco|unicef|who\b|wto|imf|world bank|saarc|asean|brics|g-20|g20|nato|commonwealth|security council|non-aligned|nam\b|bimstec|quad|sco\b
"""
R = collections.defaultdict(list)
for line in RULES.strip().splitlines():
    s, g, t, rx = line.split('|', 3)
    R[s].append((g, t, re.compile(r'\b(?:' + rx + ')', re.I)))

ART = re.compile(r'(?i)\barticles?\s*(\d{1,3}[A-Z]?)')
AMD = re.compile(r'(?i)\b(\d{1,3})(?:st|nd|rd|th)\s+(?:constitutional\s+)?amendment')
SCH = re.compile(r'(?i)\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)\s+schedule')
YEAR = re.compile(r'\b(1[0-9]{3}|20[0-2][0-9])\b')

con = sqlite3.connect(DB)
q = pd.read_sql("select * from questions", con)
txt = (q.question + ' ' + q.option_a + ' ' + q.option_b + ' ' + q.option_c + ' ' + q.option_d + ' ' + q.answer_text.fillna('')).fillna('')
tg, th, ent, kt = [], [], [], []
for s, t in zip(q.subject, txt):
    g = th_ = ''
    best = 0
    for gg, tt, rx in R.get(s, []):
        n = len({m.group(0).lower() for m in rx.finditer(t)})
        if n > best:
            best, g, th_ = n, gg, tt
    if s in R and not g:
        g, th_ = 'Other', 'Unmatched (some misfiled)'
    terms = []
    for gg, tt, rx in R.get(s, []):
        terms += [re.sub(r'\s+', ' ', m.group(0)).strip().lower() for m in rx.finditer(t)]
    kt.append('; '.join(dict.fromkeys(x for x in terms if len(x) > 2 and not x.isdigit())))
    e = []
    if s == 'Polity':
        e += ['Article ' + a.upper() for a in ART.findall(t)] + [a + ' Amendment' for a in AMD.findall(t)] + [x.title() + ' Schedule' for x in SCH.findall(t)]
    tg.append(g); th.append(th_); ent.append('; '.join(dict.fromkeys(e)))
q['theme_group'], q['theme'], q['entities'], q['key_terms'] = tg, th, ent, kt
# history: years mentioned in question + options (pre-exam years only)
hy = []
for s, t, cy in zip(q.subject, txt, q.year):
    ys = [int(y) for y in YEAR.findall(t)] if s == 'History' else []
    hy.append('; '.join(str(y) for y in dict.fromkeys(ys) if 600 <= y <= 1990))
q['years_mentioned'] = hy

for col in ('theme_group', 'theme', 'entities', 'years_mentioned', 'key_terms'):
    try:
        con.execute(f'ALTER TABLE questions ADD COLUMN {col} TEXT')
    except sqlite3.OperationalError:
        pass
con.executemany('UPDATE questions SET theme_group=?, theme=?, entities=?, years_mentioned=?, key_terms=? WHERE id=?',
                list(zip(q.theme_group, q.theme, q.entities, q.years_mentioned, q.key_terms, q.id)))
con.commit(); con.close()
# keep the CSV in step with the database
csvp = B + 'dataset/assam_pyq_all_questions.csv'
c = pd.read_csv(csvp, dtype=str)
K = ['theme_group', 'theme', 'entities', 'years_mentioned', 'key_terms']
c = c.drop(columns=[x for x in K if x in c]).merge(q[['id'] + K], on='id', how='left')
c.to_csv(csvp, index=False)

d = q[q.subject.isin(['History', 'Geography', 'Polity']) & (q.status == 'classified')]
for s in ('History', 'Geography', 'Polity'):
    x = d[d.subject == s]
    print('==', s, len(x), 'other:', (x.theme_group == 'Other').sum())
    print(x.theme.value_counts().head(30).to_string())
