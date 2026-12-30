"""Shared Roman Hindi normalization for local and consented online translation."""
from functools import lru_cache
import re
import threading

# M2M100 expects Hindi in Devanagari. Keep English words and names intact.
_words = dict(pair.split(":") for pair in """
mai:मैं main:मैं mei:में mein:में tum:तुम tumhe:तुम्हें tumhara:तुम्हारा tumhari:तुम्हारी aap:आप
aapko:आपको apne:अपने apni:अपनी mera:मेरा meri:मेरी mere:मेरे mujhe:मुझे ham:हम hum:हम ye:ये
yeh:यह wo:वो woh:वह usko:उसको kya:क्या kyu:क्यों kyun:क्यों kab:कब kahan:कहाँ kaha:कहाँ
kaise:कैसे kaisi:कैसी kaisa:कैसा kaun:कौन kar:कर rahi:रही rahe:रहे raha:रहा karna:करना karo:करो
kiya:किया karte:करते karti:करती hai:है hain:हैं ho:हो hoon:हूँ tha:था thi:थी the:थे hoga:होगा
hogi:होगी aaj:आज kal:कल parso:परसों abhi:अभी ab:अब yahan:यहाँ wahan:वहाँ roz:रोज़ subah:सुबह
sham:शाम shaam:शाम raat:रात din:दिन samay:समय baje:बजे ka:का ki:की ke:के ko:को par:पर se:से
tak:तक liye:लिए aur:और bhi:भी nahi:नहीं haan:हाँ ha:हाँ na:ना mat:मत kuch:कुछ bahut:बहुत
acha:अच्छा achha:अच्छा accha:अच्छा theek:ठीक thik:ठीक batao:बताओ batana:बताना baat:बात suno:सुनो
aa:आ aao:आओ aana:आना ana:आना aaoge:आओगे aaogi:आओगी aya:आया aaya:आया ja:जा jao:जाओ jana:जाना
jaoge:जाओगे gaye:गए gaya:गया gayi:गई mil:मिल milte:मिलते ghar:घर kaam:काम padhai:पढ़ाई khana:खाना
khaya:खाया paani:पानी pani:पानी chahiye:चाहिए le:ले dena:देना de:दे lana:लाना bhej:भेज
denge:देंगे school:स्कूल mausam:मौसम dost:दोस्त saath:साथ chal:चल chalo:चलो chalte:चलते tu:तू
tujhe:तुझे tumko:तुमको mujhko:मुझको mujhse:मुझसे tumse:तुमसे tumhare:तुम्हारे tera:तेरा teri:तेरी
tere:तेरे usne:उसने usse:उससे mujhme:मुझमें hamara:हमारा maine:मैंने uska:उसका unko:उनको
aapse:आपसे apna:अपना apko:आपको aapka:आपका bahar:बाहर andar:अंदर jaldi:जल्दी der:देर phir:फिर
fir:फिर baad:बाद pehle:पहले toh:तो isliye:इसलिए kyunki:क्योंकि bas:बस kabhi:कभी agar:अगर
lekin:लेकिन pata:पता pyaar:प्यार yaad:याद pasand:पसंद baatein:बातें pagal:पागल dusht:दुष्ट
naraz:नाराज़ gussa:गुस्सा pareshan:परेशान khush:खुश bhook:भूख neend:नींद lagi:लगी lag:लग aayi:आई
aaunga:आऊँगा aaungi:आऊँगी jaana:जाना jaungi:जाऊँगी jaunga:जाऊँगा jaati:जाती jaata:जाता
karunga:करूँगा karungi:करूँगी karoge:करोगे karogi:करोगी karu:करूँ karun:करूँ sakta:सकता
sakti:सकती sakte:सकते milna:मिलना milenge:मिलेंगे bata:बता bataoge:बताओगे padhna:पढ़ना padh:पढ़
likh:लिख samajh:समझ samjha:समझा sun:सुन bol:बोल bolo:बोलो dekh:देख dekha:देखा dekho:देखो
bhejna:भेजना dhool:धूल chai:चाय kitab:किताब kitaab:किताब khila:खिला baarish:बारिश baar:बार
zyada:ज़्यादा thoda:थोड़ा sahi:सही galat:गलत koi:कोई sab:सब aapki:आपकी kidhar:किधर bada:बड़ा
rah:रह rahu:रहूँ rahen:रहें karta:करता karne:करने karni:करनी karke:करके bataogi:बताओगी
jaogi:जाओगी aayega:आएगा aayegi:आएगी samajhna:समझना achhi:अच्छी achhe:अच्छे hume:हमें tumne:तुमने
aapne:आपने tune:तूने lagta:लगता lagti:लगती lagana:लगाना laga:लगा lage:लगे dekhna:देखना
aajkal:आजकल tumlog:तुमलोग samjho:समझो bataiye:बताइए kha:खा thodi:थोड़ी maaf:माफ़ galti:गलती
merko:मुझे terko:तुझे miloge:मिलोगे milogi:मिलोगी kaafi:काफ़ी bhai:भाई yaar:यार zaroor:ज़रूर
nind:नींद paise:पैसे shukriya:शुक्रिया kisi:किसी samjhi:समझी dikkat:दिक्कत haanji:हाँजी
bilkul:बिल्कुल padha:पढ़ा waqt:वक़्त
janti:जानती jaanti:जानती jante:जानते jaante:जानते janta:जानता jaanta:जानता
uske:उसके unke:उनके iske:इसके inke:इनके hamare:हमारे humare:हमारे
ek:एक kitna:कितना kitni:कितनी kitne:कितने kis:किस kisko:किसको kisse:किससे
kiski:किसकी kiska:किसका kiske:किसके unse:उनसे hamesha:हमेशा
mila:मिला mili:मिली mile:मिले milega:मिलेगा milegi:मिलेगी jayenge:जाएँगे jayegi:जाएगी jayega:जाएगा
ghumne:घूमने ghoomne:घूमने bazar:बाज़ार bazaar:बाज़ार fikar:फ़िक्र fikr:फ़िक्र zarurat:ज़रूरत
samjh:समझ samjhao:समझाओ badiya:बढ़िया badhiya:बढ़िया
karwa:करवा doge:दोगे dogi:दोगी dunga:दूँगा dungi:दूँगी bhejunga:भेजूँगा bhejungi:भेजूँगी
ruko:रुको
ladka:लड़का ladki:लड़की ladke:लड़के ladkiyan:लड़कियाँ bevakoof:बेवकूफ़ samajhdar:समझदार
kyon:क्यों kyuki:क्योंकि intezar:इंतज़ार
""".split())
_words.update(kardo="कर दो", karlo="कर लो", hojayega="हो जाएगा", hojayegi="हो जाएगी")
_words.update(chahta="चाहता", chahti="चाहती", chahte="चाहते", aapse="आपसे",
              chahunga="चाहूँगा", chahungi="चाहूँगी", khaya="खाया", liya="लिया")
_roman = {value: key for key, value in _words.items()}
_roman.update({"मुझे": "mujhe", "तुझे": "tujhe", "जाना": "jana",
               "धूल": "dhool", "हूँ": "hoon", "नहीं": "nahi", "हाँ": "haan",
               "कहाँ": "kahan", "ठीक": "theek", "अच्छा": "achha", "आना": "aana",
               "पानी": "paani", "जाऊँगा": "jaunga", "जाऊँगी": "jaungi"})
_consonants = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळक़ख़ग़ज़ड़ढ़फ़",
                       "k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h l q kh gh z d dh f".split(), strict=True))
_sounds = dict(zip("अआइईउऊऋएऐओऔािीुूृेैोौंँःॉऑ",
                   "a aa i ee u oo ri e ai o au aa i ee u oo ri e ai o au n n h o o".split(), strict=True))


def romanize(text):
    def convert(match):
        word = match[0]
        if word in _roman:
            return _roman[word]
        letters = word.replace("़", "")
        result = []
        for i, letter in enumerate(letters):
            if letter in _consonants:
                result.append(_consonants[letter])
                if i+1 < len(letters) and letters[i+1] not in "ािीुूृेैोौॉ्":
                    result.append("a")
            elif letter in _sounds:
                result.append(_sounds[letter])
        return "".join(result) or word
    return re.sub("[ऀ-ॣ]+", convert, text).replace("।", ".")


_short = dict(pair.split(":") for pair in """
btao:batao btana:batana bta:bata nhi:nahi kr:kar krna:karna rhi:rahi rha:raha rhe:rahe mjhe:mujhe
tm:tum kro:karo kb:kab kse:kaise kyu:kyun h:hai hu:hoon mujhy:mujhe mjh:mujhe mjhy:mujhe
muje:mujhe mjko:mujhko mjhko:mujhko tujhy:tujhe tjhe:tujhe tjh:tujhe tumhy:tumhe tmhe:tumhe
tmko:tumko tmhara:tumhara tmhari:tumhari apka:aapka apko:aapko mne:maine mene:maine mra:mera
mre:mere mri:meri kyaaa:kya kyaa:kya kyuun:kyun khn:kahan kaha:kahan kidhr:kidhar kesa:kaisa
kesi:kaisi ksi:kaisi kon:kaun kch:kuch kuchh:kuch nh:nahi nahin:nahi nai:nahi nhii:nahi nhe:nahi
han:haan haa:haan bht:bahut bhut:bahut bhot:bahut bohot:bahut bahot:bahut bda:bada abi:abhi
kbhi:kabhi jldi:jaldi phle:pehle aj:aaj kl:kal subh:subah sbh:subah ghr:ghar rhu:rahu rhee:rahi
rh:rah rhn:rahen krta:karta krti:karti krte:karte krne:karne krni:karni krke:karke krunga:karunga
krugi:karungi krungi:karungi kroge:karoge krogi:karogi kru:karu krun:karun krdo:kardo krlo:karlo
kruu:karu btaoge:bataoge btaogi:bataogi jauga:jaunga jaugi:jaungi ayega:aayega aaygi:aayegi
ayegi:aayegi aauga:aaunga aaugi:aaungi gya:gaya gyi:gayi gye:gaye aaogey:aaoge aoge:aaoge
aogi:aaogi pta:pata pyr:pyaar pyar:pyaar yad:yaad psnd:pasand smjh:samajh smjha:samjha
smjhna:samajhna skta:sakta skti:sakti skte:sakte chahie:chahiye chaiye:chahiye chye:chahiye
thk:theek thik:theek acha:achha accha:achha achi:achhi ache:achhe dostt:dost dhust:dusht
dhusht:dusht dst:dost dosth:dost hn:hoon hun:hoon hnn:haan hme:hume lgi:lagi lga:laga lg:lag
lge:lage lgta:lagta lgti:lagti lgana:lagana dkkat:dikkat dkt:dikkat smjho:samjho tmne:tumne
smjhi:samjhi smz:samajh smj:samajh thda:thoda thdi:thodi bhy:bhai hnji:haanji blkl:bilkul
jroor:zaroor jrur:zaroor zarur:zaroor mloge:miloge mlogi:milogi pdhai:padhai pdha:padha pdh:padh
pdhna:padhna sath:saath wqt:waqt
pagl:pagal jnti:janti jnte:jante jnta:janta
glt:galat galath:galat shi:sahi naraaz:naraz khus:khush preshaan:pareshan pareshaan:pareshan
vo:woh ldka:ladka ldki:ladki ldke:ladke lrka:ladka lrki:ladki bevkuf:bevakoof bewkuf:bevakoof
bewakoof:bevakoof bevkoof:bevakoof bewkoof:bevakoof bewakuf:bevakoof bevakuf:bevakoof
ktna:kitna ktni:kitni ktne:kitne kyuuki:kyunki bje:baje btna:batana jrurt:zarurat smjhao:samjhao
""".split())
_short.update(chahta="chahta", chhta="chahta", chhti="chahti", chahte="chahte",
              apse="aapse", chtaa="chahta", chahti="chahti")
_chat = {"hlo": "Hello", "gud mrng": "Good morning", "gm": "Good morning",
         "gn": "Good night", "kkrh": "तुम क्या कर रहे हो?", "kkrho": "तुम क्या कर रहे हो?"}

# Ambiguous English words and initials alone are not evidence of Hindi.
_ambiguous = set("a an main the to me is or us par se de wo mat sun school rat gr bas hi ho ha h hu q ky tm kr kb kl bd pe ap mila mile tune ek".split())
_token = re.compile(r"https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+|[@#]\w+|\x60[^\x60]*\x60|\b[A-Za-z]+\b", re.I)
_lock = threading.Lock()
_possessive = r"(?:^|\s)(?:(?:us|un|is|in|aap|ap)?ke|(?:me|te|tumha|h[au]ma)re|उसके|उनके|इसके|इनके|आपके|मेरे|तेरे|तुम्हारे|हमारे|के)\s+"


def _key(word):
    word = word.lower().replace("aa", "a").replace("ee", "i").replace("oo", "u")
    return re.sub(r"(.)\1+", r"\1", word)


def _skeleton(word):
    # Chat spelling often drops internal vowels. Keep the ending for gender/tense.
    return re.sub("[aeiou]", "", word[:-1]) + word[-1:]


@lru_cache(maxsize=1)
def _lexicon():
    from wordfreq import top_n_list
    english = set(top_n_list("en", 30000))
    index = {}
    variants = {}
    for word in top_n_list("hi", 30000):
        if re.fullmatch("[ऀ-ॣ]{2,}", word):
            latin = romanize(word)
            spelling = _key(latin)
            if len(spelling) >= 3:
                index.setdefault(spelling, word)
                # Written Hindi often drops a schwa before a verb ending:
                # dekhane -> dekhne, bolatee -> bolti, sochataa -> sochta.
                if re.search(r"[क-ह][नत](?:ा|े|ी)$", word):
                    stem = romanize(word[:-2])
                    if len(stem) >= 2:
                        variants.setdefault(_key(stem + romanize(word[-2:])), word)
    for spelling, word in variants.items():
        index.setdefault(spelling, word)
        if spelling.endswith("ne") and spelling[:-2] in _words:
            english.discard(spelling)
    for latin, word in _words.items():
        index[_key(latin)] = word
    short = {}
    for spelling, word in index.items():
        compact = _skeleton(spelling)
        if len(compact) >= 4 and short.setdefault(compact, word) != word:
            short[compact] = None  # Don't guess when multiple Hindi words fit.
    return index, english, short


def _expand(word):
    reduced = re.sub(r"(.)\1{2,}", r"\1\1", word.lower())
    return _short.get(reduced, reduced)


def prepare(text):
    # Detect languages per sentence so an English sentence next to Hindi stays intact.
    parts = re.split(r"(?<=[?!.।])(\s+)", text)
    if len(parts) == 1:
        return _prepare_sentence(text)
    sources = set()
    for i in range(0, len(parts), 2):
        parts[i], source = _prepare_sentence(parts[i])
        if re.search(r"[a-zA-Zऀ-ॿ]", parts[i]):
            sources.add(source)
    result = "".join(parts)
    return result, "hi" if "hi" in sources else "en" if sources == {"en"} else "auto"


def _prepare_sentence(text):
    shortcut = _chat.get(text.strip().lower())
    if shortcut and not text.isupper():
        return shortcut, "en" if shortcut.isascii() else "hi"
    tokens = [m[0] for m in _token.finditer(text) if m[0].isascii() and m[0].isalpha()]
    if not tokens:
        return text, "auto"
    with _lock:
        index, english, short = _lexicon()
    def candidate(raw):
        key = raw.lower()
        if raw.isupper() and len(raw)>1 and key not in _words:
            return None
        if key in _ambiguous or key in english and key not in _words and key not in _short:
            return None
        expanded = _expand(raw)
        if raw.istitle() and expanded not in _words:
            return None
        return _words.get(expanded) or index.get(_key(expanded))

    strong = sum(bool(candidate(t)) for t in tokens)
    mixed = bool(re.search("[ऀ-ॣ]", text))
    shorthand = sum(t.lower() in _short for t in tokens)
    if not (strong or mixed or shorthand >= 2):
        return text, "auto"
    known = sum(t.lower() in _words and t.lower() not in _ambiguous for t in tokens)
    if not mixed and len(tokens) >= 3 and not known and strong == 1 and not shorthand and sum(t.lower() in english for t in tokens) >= len(tokens)-1:
        return text, "auto"
    if not mixed and len(tokens)>2 and strong+shorthand < len(tokens)/4 and known < 2:
        return text, "auto"

    def replace(m):
        raw = m[0]
        if not raw.isascii() or not raw.isalpha():
            return raw
        key = raw.lower()
        left = text[max(0, m.start()-45):m.start()].lower().split()
        right = text[m.end():m.end()+45].lower().split()
        prev = left[-1].strip(".,!?") if left else ""
        nxt = right[0].strip(".,!?") if right else ""
        # Distinguish "call me" from "ghar me" and "the file" from "gaye the".
        if key == "me":
            if prev in {"call","tell","give","ask","help","show","let","for","with","to","text",
                        "message","send","meet","about","remind","join","ping","contact","trust",
                        "love","miss","know","and","from","get","find","take","invite","thank"}:
                return raw
            if not prev:
                return "मैं" if nxt not in {"and","too"} else raw
            if nxt in {"at", "on", "the", "to", "a", "your", "please"}:
                return raw
            return "में"
        if key == "the" and nxt in english and nxt not in _words:
            return raw
        if key == "main" and nxt in english and nxt not in _words and prev in {"the","a","at","on"}:
            return raw
        if key == "to":
            return raw if prev in english and prev not in _words and prev not in _short else "तो"
        if key in ("pe", "pr"):
            return "पर" if not raw.isupper() else raw
        if key == "ap" and not raw.isupper():
            return "आप"
        if key == "ki" and nxt in {"ye", "yeh", "wo", "woh", "tum", "aap", "mai", "main", "kya", "hum"}:
            return "कि"
        # "bare me" means "about" after a Hindi possessive. Keep English "me" intact.
        if key in ("bare", "baare", "barey", "baarey") and re.match(
                r"\s+(?:(?:me|mein|mei|m)\b|में)", text[m.end():], re.I) and re.search(
                _possessive + "$", text[:m.start()], re.I):
            return "बारे"
        if not raw.isupper() and key == "m" and strong:
            return "मैं" if not text[:m.start()].strip() else "में"
        if key == "kha" and re.match(r"\s+(?:ho|hai|hain|h|the|thi|tha)\b", text[m.end():], re.I):
            return "कहाँ"
        if key == "bat" and re.match(r"\s+(?:k(?:a)?r\w*|sun\w*|bata\w*)\b", text[m.end():], re.I):
            return "बात"
        if key == "dust" and re.match(r"\s+(ho|h|hai|hain|tha|thi|the|हो|है|हैं)\b", text[m.end():], re.I):
            return "दुष्ट"
        if key == "dust" or raw.isupper() and len(raw)>1 and key not in _words:
            return raw
        if key in ("main","the","sun","rat","school","mat") and not strong:
            return raw
        match = _words.get(_expand(raw)) or candidate(raw)
        if not match and (mixed or known) and raw.islower() and key not in english and key not in _ambiguous:
            spelling = _key(raw)
            if len(spelling) >= 4 and not re.search("[aeiou]", spelling[:-1]):
                match = short.get(spelling)
        return match or raw

    result = _token.sub(replace, text)
    if result == text:
        return text, "hi" if mixed and re.search(r"(?:^|\s)(?:है|हैं|हूँ|तुम|मुझे|मैं|क्या)(?=\s|[?.!।]|$)", text) else "auto"
    result = re.sub(r"आज\s*कल", "इन दिनों", result)
    if re.search(r"(?:^|\s)हो(?:[?.!]|$)", result) and not re.search(r"(तुम|आप|तू|मैं|हम)", result):
        result = "तुम " + result
    if set(result.split()) & {"क्या","कैसे","कैसी","कब","कहाँ","क्यों","कितना","कितनी","कितने","कौन","किस","किसका","किसकी"} and not re.search(r"[?!.।]$", result):
        result += "?"
    return result, "hi"


_scripts = {"hi": "[ऀ-ॿ]", "mr": "[ऀ-ॿ]", "gu": "[઀-૿]", "ta": "[஀-௿]",
            "te": "[ఀ-౿]", "pa": "[਀-੿]", "bn": "[ঀ-৿]"}


def matches_target(result, target):
    """Reject obvious wrong-script output, without requiring all words to change."""
    script = _scripts.get(target)
    return not script or not any(c.isalpha() for c in result) or bool(re.search(script, result))
