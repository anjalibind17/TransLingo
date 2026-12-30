'use strict';
const $=id=>document.getElementById(id);
const icons={chat:'<path d="M20 11.5a8 8 0 0 1-8 8H5l-2 2v-6a8 8 0 1 1 17-4Z"/><path d="M8 10h8M8 14h5"/>',users:'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2M16 5a3 3 0 0 1 0 6M21 20v-2a6 6 0 0 0-4-5.7"/>',language:'<path d="M3 5h12M9 2v3M5 6c0 4.5 3.5 8 8 10M13 6c0 4.5-3.5 8-8 10M12 21l5-12 5 12M14 17h6"/>',help:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 0 1 6 0c0 2-3 2-3 4M12 17h.01"/>',settings:'<path d="m10 3-1 3-3 1-3 2 1 3-1 3 3 2 3 1 1 3h4l1-3 3-1 3-2-1-3 1-3-3-2-3-1-1-3z"/><circle cx="12" cy="12" r="3"/>',compose:'<path d="M12 5H5v15h15v-7M14 10l5-5 3 3-5 5-4 1z"/>',search:'<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/>',swap:'<path d="M4 8h15l-4-4M20 16H5l4 4M19 8l-4 4M5 16l4-4"/>',globe:'<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',chevron:'<path d="m6 9 6 6 6-6"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/>',spark:'<path d="M12 2c0 6-3 9-9 10 6 1 9 4 9 10 1-6 4-9 10-10-6-1-9-4-10-10ZM5 3v5M2 5h6"/>',eye:'<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',devices:'<rect x="2" y="4" width="16" height="12" rx="2"/><rect x="14" y="11" width="8" height="11" rx="2"/><path d="M7 21h5M10 16v5"/>',external:'<path d="M14 3h7v7M21 3l-9 9M11 5H4v15h15v-7"/>',close:'<path d="m6 6 12 12M18 6 6 18"/>',send:'<path d="m3 11 18-8-7 18-3-8-8-2ZM11 13 21 3"/>',back:'<path d="m14 6-6 6 6 6M8 12h12"/>',check:'<path d="m3 12 5 5 10-10M13 17l8-10"/>'};
icons.userPlus='<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a7 7 0 0 1 14 0v2M19 7v8M15 11h8"/>';
const svg=name=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(icons[name]||'')+'</svg>';
function fillIcons(root=document){root.querySelectorAll('[data-icon]').forEach(e=>e.innerHTML=svg(e.dataset.icon))}
fillIcons();
// Only these languages are selectable. Other codes can still occur in chat history.
const choices={en:'English',hi:'Hindi',ta:'Tamil',fr:'French',bn:'Bengali',mr:'Marathi',te:'Telugu',gu:'Gujarati',pa:'Punjabi','hi-Latn':'Hinglish'};
const selectable=Object.keys(choices);
const languages={...choices,hi:'Hindi','hi-Latn':'Hinglish',en:'English',es:'Spanish',fr:'French',de:'German',bn:'Bengali',mr:'Marathi',ta:'Tamil',te:'Telugu',av:'Avar'};
const phrases=[
 ['Hello! How are you?','नमस्ते! आप कैसे हैं?','¡Hola! ¿Cómo estás?','Salut ! Comment vas-tu ?','Hallo! Wie geht es dir?','Namaste! Aap kaise hain?','নমস্কার! আপনি কেমন আছেন?','नमस्कार! तुम्ही कसे आहात?','வணக்கம்! எப்படி இருக்கிறீர்கள்?','నమస్కారం! మీరు ఎలా ఉన్నారు?','ВорчӀами! Мун щабула?','નમસ્તે! તમે કેમ છો?','ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?','ನಮಸ್ಕಾರ! ನೀವು ಹೇಗಿದ್ದೀರಿ?',['namaste aap kaise hain','hello kaise ho']],
 ["I'm good, thank you!",'मैं ठीक हूँ, धन्यवाद!','¡Estoy bien, gracias!','Je vais bien, merci !','Mir geht es gut, danke!','Main theek hoon, thank you!','আমি ভালো আছি, ধন্যবাদ!','मी ठीक आहे, धन्यवाद!','நன்றாக இருக்கிறேன், நன்றி!','నేను బాగున్నాను, ధన్యవాదాలు!','Дун лъикӀ вуго, баркала!','હું મજામાં છું, આભાર!','ਮੈਂ ਠੀਕ ਹਾਂ, ਧੰਨਵਾਦ!','ನಾನು ಚೆನ್ನಾಗಿದ್ದೇನೆ, ಧನ್ಯವಾದಗಳು!',['i am fine','i am good','i am fine thank you','main thik hu','mai thik hu','main theek hoon','mai thik hun','main thik hun','मैं ठीक हूँ','मैं ठीक हूं']],
 ['Nice to meet you!','आपसे मिलकर खुशी हुई!','¡Encantado de conocerte!','Ravi de te rencontrer !','Schön, dich kennenzulernen!','Aapse milkar khushi hui!','আপনার সঙ্গে দেখা হয়ে ভালো লাগল!','तुम्हाला भेटून आनंद झाला!','உங்களைச் சந்தித்ததில் மகிழ்ச்சி!','మిమ్మల్ని కలవడం సంతోషంగా ఉంది!','ЛъикӀ буго лъай-хъвай гьабизе!','તમને મળીને આનંદ થયો!','ਤੁਹਾਨੂੰ ਮਿਲ ਕੇ ਖੁਸ਼ੀ ਹੋਈ!','ನಿಮ್ಮನ್ನು ಭೇಟಿಯಾಗಿ ಸಂತೋಷವಾಯಿತು!',['nice to meet you','aapse milkar khushi hui']],
 ['Where are you from?','आप कहाँ से हैं?','¿De dónde eres?','D’où viens-tu ?','Woher kommst du?','Aap kahan se hain?','আপনি কোথা থেকে এসেছেন?','तुम्ही कुठून आलात?','நீங்கள் எந்த ஊரைச் சேர்ந்தவர்?','మీరు ఎక్కడి నుంచి వచ్చారు?','Мун киса?','તમે ક્યાંથી છો?','ਤੁਸੀਂ ਕਿੱਥੋਂ ਦੇ ਹੋ?','ನೀವು ಯಾವ ಊರಿನವರು?',['where are you from','aap kaha se ho','tum kaha se ho','aap kahan se hain','आप कहां से हैं']],
 ['I am from India.','मैं भारत से हूँ।','Soy de India.','Je viens d’Inde.','Ich komme aus Indien.','Main India se hoon.','আমি ভারত থেকে এসেছি।','मी भारतातून आले आहे.','நான் இந்தியாவைச் சேர்ந்தவர்.','నేను భారతదేశం నుంచి వచ్చాను.','Дун вуго Индиялдаса.','હું ભારતની છું.','ਮੈਂ ਭਾਰਤ ਤੋਂ ਹਾਂ।','ನಾನು ಭಾರತದವಳು.',['mai india se hu','main india se hu','main bharat se hoon','i am from india','मैं भारत से हूं']],
 ['Thank you so much!','बहुत-बहुत धन्यवाद!','¡Muchas gracias!','Merci beaucoup !','Vielen Dank!','Bahut bahut shukriya!','অনেক ধন্যবাদ!','खूप खूप धन्यवाद!','மிக்க நன்றி!','చాలా ధన్యవాదాలు!','Баркала дуе кӀудияб!','ખૂબ ખૂબ આભાર!','ਬਹੁਤ ਬਹੁਤ ਧੰਨਵਾਦ!','ತುಂಬಾ ಧನ್ಯವಾದಗಳು!',['बहुत धन्यवाद','bahut dhanyavad']],
 ['Good morning!','सुप्रभात!','¡Buenos días!','Bonjour !','Guten Morgen!','Good morning ji!','সুপ্রভাত!','सुप्रभात!','காலை வணக்கம்!','శుభోదయం!','Радал лъикӏ!','સુપ્રભાત!','ਸ਼ੁਭ ਸਵੇਰ!','ಶುಭೋದಯ!',['good morning','suprabhat','सुप्रभात']],
 ['Good night!','शुभ रात्रि!','¡Buenas noches!','Bonne nuit !','Gute Nacht!','Good night ji!','শুভরাত্রি!','शुभ रात्री!','இனிய இரவு!','శుభరాత్రి!','Сордо лъикӀ!','શુભ રાત્રિ!','ਸ਼ੁਭ ਰਾਤ!','ಶುಭ ರಾತ್ರಿ!',['good night','shubh ratri']],
 ['See you tomorrow!','कल मिलते हैं!','¡Hasta mañana!','À demain !','Bis morgen!','Kal milte hain!','কাল দেখা হবে!','उद्या भेटूया!','நாளை சந்திப்போம்!','రేపు కలుద్దాం!','Метер рихьила!','કાલે મળીએ!','ਕੱਲ੍ਹ ਮਿਲਾਂਗੇ!','ನಾಳೆ ಭೇಟಿಯಾಗೋಣ!',['see you tomorrow','kal milte hain','kal milte h']],
 ['What are you doing?','आप क्या कर रहे हैं?','¿Qué estás haciendo?','Que fais-tu ?','Was machst du?','Aap kya kar rahe hain?','আপনি কী করছেন?','तुम्ही काय करत आहात?','நீங்கள் என்ன செய்கிறீர்கள்?','మీరు ఏం చేస్తున్నారు?','Мун щабула вугев?','તમે શું કરી રહ્યા છો?','ਤੁਸੀਂ ਕੀ ਕਰ ਰਹੇ ਹੋ?','ನೀವು ಏನು ಮಾಡುತ್ತಿದ್ದೀರಿ?',['what are you doing','kya kar rahe ho','aap kya kar rahe ho','tum kya kar rahe ho','क्या कर रहे हो']],
 ['What are you doing?','तुम क्या कर रही हो?','¿Qué estás haciendo?','Que fais-tu ?','Was machst du?','Tum kya kar rahi ho?','তুমি কী করছ?','तू काय करते आहेस?','நீ என்ன செய்கிறாய்?','నువ్వు ఏం చేస్తున్నావు?','Мун щабула йигей?','તું શું કરી રહી છે?','ਤੂੰ ਕੀ ਕਰ ਰਹੀ ਹੈਂ?','ನೀನು ಏನು ಮಾಡುತ್ತಿದ್ದೀಯ?',['क्या कर रही हो','आप क्या कर रही हैं']],
 ['Yes, of course!','हाँ, बिल्कुल!','¡Sí, claro!','Oui, bien sûr !','Ja, natürlich!','Haan, bilkul!','হ্যাঁ, অবশ্যই!','हो, नक्कीच!','ஆம், நிச்சயமாக!','అవును, తప్పకుండా!','У гьай-гьай!','હા, જરૂર!','ਹਾਂ, ਬਿਲਕੁਲ!','ಹೌದು, ಖಂಡಿತ!',['yes','haan','ha','हां','हाँ','bilkul']],
 ['No problem.','कोई बात नहीं।','No hay problema.','Pas de problème.','Kein Problem.','Koi problem nahi.','কোনো সমস্যা নেই।','काही हरकत नाही.','பரவாயில்லை.','పర్వాలేదు.','Проблема гьечӀо.','કોઈ વાંધો નહીં.','ਕੋਈ ਗੱਲ ਨਹੀਂ।','ಪರವಾಗಿಲ್ಲ.',['no problem','koi baat nahi','koi bat nhi','कोई बात नहीं']],
 ['This is amazing!','यह बहुत बढ़िया है!','¡Esto es increíble!','C’est incroyable !','Das ist großartig!','Yeh bahut badhiya hai!','এটা দারুণ!','हे खूप छान आहे!','இது அருமையாக இருக்கிறது!','ఇది అద్భుతంగా ఉంది!','Гьеб гӀажаибаб жо!','આ તો અદ્ભુત છે!','ਇਹ ਬਹੁਤ ਵਧੀਆ ਹੈ!','ಇದು ಅದ್ಭುತವಾಗಿದೆ!',['this is amazing','bahut badhiya','bahut achha']],
 ['I am learning English.','मैं अंग्रेज़ी सीख रही हूँ।','Estoy aprendiendo inglés.','J’apprends l’anglais.','Ich lerne Englisch.','Main English seekh rahi hoon.','আমি ইংরেজি শিখছি।','मी इंग्रजी शिकत आहे.','நான் ஆங்கிலம் கற்றுக்கொள்கிறேன்.','నేను ఇంగ్లీష్ నేర్చుకుంటున్నాను.','Дица ингилис мацӀ лъазабулеб буго.','હું અંગ્રેજી શીખી રહી છું.','ਮੈਂ ਅੰਗਰੇਜ਼ੀ ਸਿੱਖ ਰਹੀ ਹਾਂ।','ನಾನು ಇಂಗ್ಲಿಷ್ ಕಲಿಯುತ್ತಿದ್ದೇನೆ.',['i am learning english','main english seekh rahi hu','मैं अंग्रेजी सीख रहा हूँ']],
 ['I love learning new languages.','मुझे नई भाषाएँ सीखना पसंद है।','Me encanta aprender nuevos idiomas.','J’aime apprendre de nouvelles langues.','Ich lerne gern neue Sprachen.','Mujhe nayi languages seekhna pasand hai.','নতুন ভাষা শিখতে আমার খুব ভালো লাগে।','मला नवीन भाषा शिकायला खूप आवडते.','புதிய மொழிகளைக் கற்றுக்கொள்வது எனக்கு மிகவும் பிடிக்கும்.','కొత్త భాషలు నేర్చుకోవడం నాకు చాలా ఇష్టం.','Дие бокьула цӀиял мацӀал лъазаризе.','મને નવી ભાષાઓ શીખવી બહુ ગમે છે.','ਮੈਨੂੰ ਨਵੀਆਂ ਭਾਸ਼ਾਵਾਂ ਸਿੱਖਣਾ ਬਹੁਤ ਪਸੰਦ ਹੈ।','ನನಗೆ ಹೊಸ ಭಾಷೆಗಳನ್ನು ಕಲಿಯುವುದು ತುಂಬಾ ಇಷ್ಟ.',[]],
 ['Can you help me?','क्या आप मेरी मदद कर सकते हैं?','¿Puedes ayudarme?','Peux-tu m’aider ?','Kannst du mir helfen?','Kya aap meri help kar sakte hain?','আপনি কি আমাকে সাহায্য করতে পারেন?','तुम्ही मला मदत करू शकाल का?','எனக்கு உதவ முடியுமா?','మీరు నాకు సహాయం చేయగలరా?','Дуца дие кумек гьабизе бегьилищ?','શું તમે મારી મદદ કરી શકો છો?','ਕੀ ਤੁਸੀਂ ਮੇਰੀ ਮਦਦ ਕਰ ਸਕਦੇ ਹੋ?','ನೀವು ನನಗೆ ಸಹಾಯ ಮಾಡಬಹುದೇ?',['can you help me','meri madad karoge','क्या आप मेरी मदद कर सकते हैं']],
 ['Let’s stay in touch!','चलो संपर्क में रहते हैं!','¡Sigamos en contacto!','Restons en contact !','Bleiben wir in Kontakt!','Chalo touch mein rehte hain!','চলুন যোগাযোগ রাখি!','आपण संपर्कात राहूया!','தொடர்பில் இருப்போம்!','మనం తరచూ మాట్లాడుకుందాం!','РачӀа бухьеналда рукӀине!','ચાલો સંપર્કમાં રહીએ!','ਆਓ ਸੰਪਰਕ ਵਿੱਚ ਰਹੀਏ!','ಸಂಪರ್ಕದಲ್ಲಿರೋಣ!',[]],
 ['How was your day?','आपका दिन कैसा रहा?','¿Cómo fue tu día?','Comment s’est passée ta journée ?','Wie war dein Tag?','Aapka din kaisa raha?','আপনার দিনটা কেমন গেল?','तुमचा दिवस कसा गेला?','இன்று உங்கள் நாள் எப்படி இருந்தது?','ఈ రోజు మీకు ఎలా గడిచింది?','Дур къо кин араб?','તમારો દિવસ કેવો રહ્યો?','ਤੁਹਾਡਾ ਦਿਨ ਕਿਵੇਂ ਰਿਹਾ?','ನಿಮ್ಮ ದಿನ ಹೇಗಿತ್ತು?',['how was your day','aapka din kaisa tha','din kaisa raha']],
 ['I am doing well.','मैं अच्छी हूँ।','Estoy bien.','Je vais bien.','Mir geht es gut.','Main achhi hoon.','আমি ভালো আছি।','मी मजेत आहे.','நான் நலமாக இருக்கிறேன்.','నేను బాగున్నాను.','Дир иш лъикӀ буго.','હું મજામાં છું.','ਮੈਂ ਵਧੀਆ ਹਾਂ।','ನಾನು ಚೆನ್ನಾಗಿದ್ದೇನೆ.',['main achhi hu','mai achhi hu','main acchi hu','मैं अच्छा हूँ']],
 ['Hello! I’m Anjali.','नमस्ते! मैं अंजलि हूँ।','¡Hola! Soy Anjali.','Salut ! Je suis Anjali.','Hallo! Ich bin Anjali.','Hello! Main Anjali hoon.','নমস্কার! আমি অঞ্জলি।','नमस्कार! मी अंजली आहे.','வணக்கம்! நான் அஞ்சலி.','నమస్కారం! నేను అంజలిని.','ВорчӀами! Дун Анжали вуго.','નમસ્તે! હું અંજલિ છું.','ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਅੰਜਲੀ ਹਾਂ।','ನಮಸ್ಕಾರ! ನಾನು ಅಂಜಲಿ.',[]],
 ['I’m exploring TransLingo today.','मैं आज TransLingo इस्तेमाल कर रही हूँ।','Hoy estoy explorando TransLingo.','Je découvre TransLingo aujourd’hui.','Ich erkunde heute TransLingo.','Main aaj TransLingo explore kar rahi hoon.','আজ আমি TransLingo ব্যবহার করে দেখছি।','आज मी TransLingo वापरून पाहत आहे.','இன்று நான் TransLingo பயன்படுத்திப் பார்க்கிறேன்.','ఈ రోజు నేను TransLingo వాడి చూస్తున్నాను.','Дица жакъа TransLingo цӀех-рех гьабулеб бугин.','હું આજે TransLingo અજમાવી રહી છું.','ਮੈਂ ਅੱਜ TransLingo ਅਜ਼ਮਾ ਰਹੀ ਹਾਂ।','ನಾನು ಇಂದು TransLingo ಬಳಸಿ ನೋಡುತ್ತಿದ್ದೇನೆ.',[]],
 ['I am happy to chat with you.','आपसे बात करके खुशी हुई।','Me alegra hablar contigo.','Je suis ravi de discuter avec toi.','Ich freue mich, mit dir zu sprechen.','Aapse chat karke khushi hui.','আপনার সঙ্গে কথা বলে ভালো লাগছে।','तुमच्याशी बोलून आनंद झाला.','உங்களுடன் பேசுவது மகிழ்ச்சியாக இருக்கிறது.','మీతో మాట్లాడటం సంతోషంగా ఉంది.','Дун вохарав вуго нужергун гара-чӀвари гьабизе.','તમારી સાથે વાત કરીને આનંદ થયો.','ਤੁਹਾਡੇ ਨਾਲ ਗੱਲ ਕਰਕੇ ਖੁਸ਼ੀ ਹੋਈ।','ನಿಮ್ಮೊಂದಿಗೆ ಮಾತನಾಡಲು ಸಂತೋಷವಾಗುತ್ತಿದೆ.',[]],
 ['What is your name?','आपका नाम क्या है?','¿Cómo te llamas?','Comment t’appelles-tu ?','Wie heißt du?','Aapka naam kya hai?','আপনার নাম কী?','तुमचे नाव काय आहे?','உங்கள் பெயர் என்ன?','మీ పేరు ఏమిటి?','Дуда цӀар щиб?','તમારું નામ શું છે?','ਤੁਹਾਡਾ ਨਾਮ ਕੀ ਹੈ?','ನಿಮ್ಮ ಹೆಸರೇನು?',['what is your name','aapka naam kya hai','tumhara naam kya hai','आपका नाम क्या है']],
 ['I am busy right now.','मैं अभी व्यस्त हूँ।','Estoy ocupado ahora mismo.','Je suis occupé en ce moment.','Ich bin gerade beschäftigt.','Main abhi busy hoon.','আমি এখন ব্যস্ত আছি।','मी सध्या व्यस्त आहे.','நான் இப்போது வேலையாக இருக்கிறேன்.','నేను ప్రస్తుతం పనిలో ఉన్నాను.','Дун гьабсагӀаталда машгъуллъун вуго.','હું અત્યારે વ્યસ્ત છું.','ਮੈਂ ਇਸ ਵੇਲੇ ਰੁੱਝੀ ਹੋਈ ਹਾਂ।','ನಾನು ಈಗ ಕೆಲಸದಲ್ಲಿದ್ದೇನೆ.',['main busy hu','mai busy hu']],
 ['Talk to you later.','बाद में बात करते हैं।','Hablamos luego.','On se parle plus tard.','Bis später.','Baad mein baat karte hain.','পরে কথা হবে।','नंतर बोलूया.','பிறகு பேசலாம்.','తర్వాత మాట్లాడుకుందాం.','Хадуб кӀалъала нужеда.','પછી વાત કરીએ.','ਬਾਅਦ ਵਿੱਚ ਗੱਲ ਕਰਾਂਗੇ।','ಆಮೇಲೆ ಮಾತನಾಡೋಣ.',['baad me baat karte h','baad me bat karte hai','bad me baat karte hain']],
 ['Have a great day!','आपका दिन शुभ हो!','¡Que tengas un buen día!','Passe une excellente journée !','Hab einen schönen Tag!','Aapka din achha rahe!','আপনার দিনটি ভালো কাটুক!','तुमचा दिवस छान जावो!','இன்றைய நாள் இனிதாக அமையட்டும்!','మీ రోజు బాగా గడవాలి!','КӀудияб къо букӀаги!','તમારો દિવસ સરસ રહે!','ਤੁਹਾਡਾ ਦਿਨ ਵਧੀਆ ਰਹੇ!','ನಿಮ್ಮ ದಿನ ಚೆನ್ನಾಗಿರಲಿ!',[]],
 ['Hello!','नमस्ते!','¡Hola!','Salut !','Hallo!','Namaste!','নমস্কার!','नमस्कार!','வணக்கம்!','నమస్కారం!','ВорчӀами!','નમસ્તે!','ਸਤ ਸ੍ਰੀ ਅਕਾਲ!','ನಮಸ್ಕಾರ!',['hi','namaste','हेलो']],
 ['How are you?','आप कैसे हैं?','¿Cómo estás?','Comment vas-tu ?','Wie geht es dir?','Aap kaise hain?','আপনি কেমন আছেন?','तुम्ही कसे आहात?','எப்படி இருக்கிறீர்கள்?','మీరు ఎలా ఉన్నారు?','Мун щабула?','તમે કેમ છો?','ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?','ನೀವು ಹೇಗಿದ್ದೀರಿ?',['aap kaise ho','tum kaise ho','कैसे हो','kaise ho']],
 ['Thank you.','धन्यवाद।','Gracias.','Merci.','Danke.','Shukriya!','ধন্যবাদ।','धन्यवाद.','நன்றி.','ధన్యవాదాలు.','Баркала.','આભાર.','ਧੰਨਵਾਦ।','ಧನ್ಯವಾದಗಳು.',['thanks','shukriya','dhanyavad','dhanyawad','शुक्रिया']]
];
const codes=['en','hi','es','fr','de','hi-Latn','bn','mr','ta','te','av','gu','pa','kn'];
const norm=s=>s.normalize('NFKC').toLowerCase().replace(/[\p{P}\p{S}]/gu,' ').replace(/\s+/g,' ').trim();
// Match the whole message so "hi" never changes a longer word like "high".
function phraseKey(text){
 return norm(text)
   .replace(/^(?:tum |aap )?kaisi (?:ho|hain)$/,'kaise ho')
   .replace(/^(?:(?:tum|aap) )?k(?:ya|ia) k(?:a)?r (?:rhi|rahi|rhee) (?:ho|h|hai|hain)(?: tum| aap)?$/,'tum kya kar rahi ho')
   .replace(/^(?:(?:tum|aap) )?k(?:ya|ia) k(?:a)?r (?:rhe|rahe|rha|raha) (?:ho|h|hai|hain)(?: tum| aap)?$/,'aap kya kar rahe hain')
   .replace(/^(?:hi+|hey+|hel+o+)(?= |$)/,'hello')
   .replace(/^(hello )?(?:how (?:r|are) (?:u|you)|hru)$/,(_,greeting)=>(greeting||'')+'how are you');
}
const phraseIndex=new Map();
// Short standalone words have little context for the sentence translator.
// Index them separately so a longer message still goes through full translation.
const glossary=new Map();
for(const entry of [
 {en:'dust',hi:'धूल',ta:'தூசி',fr:'poussière',bn:'ধুলো',mr:'धूळ',te:'దుమ్ము',gu:'ધૂળ',pa:'ਧੂੜ',kn:'ಧೂಳು','hi-Latn':'dhool'},
 {en:'friend',hi:'दोस्त',ta:'நண்பர்',fr:'ami',bn:'বন্ধু',mr:'मित्र',te:'స్నేహితుడు',gu:'મિત્ર',pa:'ਦੋਸਤ',kn:'ಸ್ನೇಹಿತ','hi-Latn':'dost'}
]){
 for(const word of Object.values(entry))glossary.set(norm(word),entry);
}
for(const row of phrases){
 codes.forEach((lang,i)=>{
   const key=phraseKey(row[i]);
   if(!phraseIndex.get(key)?.lang)phraseIndex.set(key,{row,lang});
 });
 for(const alias of row[codes.length]){
   const key=phraseKey(alias);
   if(!phraseIndex.has(key))phraseIndex.set(key,{row});
 }
}
function phraseTranslate(text,target){
 return phraseIndex.get(phraseKey(text))?.row[codes.indexOf(target)]??null;
}
let state, active, filter='all', showPhrases=false, renderCounter=0;
icons.single='<path d="m5 12 4 4L19 6"/>';
const cache=new Map(), translators=new Map();
const viewer=()=>state.me, viewerId=()=>viewer().id;
const partner=()=>state.contacts.find(c=>c.id===active);
const workspace=document.querySelector('.workspace');
function options(filter=''){
 const q=filter.trim().toLowerCase();
 return Object.entries(choices).filter(([code,name])=>!q||name.toLowerCase().includes(q)||code.toLowerCase()===q)
   .map(([code,name])=>'<option value="'+esc(code)+'">'+esc(name)+'</option>').join('');
}
function fillLanguagePicker(){
 const select=$('my-language'),filter=$('language-search').value;
 select.innerHTML=options(filter);
 if(!select.options.length)select.add(new Option('No languages found',''));
 select.value=viewer().lang;
 if(!select.options[0]?.value){select.selectedIndex=0;return}
 if(select.selectedIndex<0&&filter.trim()&&select.options[0]?.value){
   const prompt=new Option('Choose a language','');
   prompt.disabled=true;
   select.add(prompt,0);
   select.selectedIndex=0;
 }
}
$('language-search').oninput=fillLanguagePicker;
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function initials(name){return name.trim().split(/\s+/).slice(0,2).map(s=>s[0].toUpperCase()).join('')}
function setAvatar(el,p){el.textContent=initials(p.name);el.style.background=p.color[0];el.style.color=p.color[1]}
function avatarHtml(p,extra=''){return '<div class="avatar '+extra+'" style="background:'+p.color[0]+';color:'+p.color[1]+'">'+esc(initials(p.name))+'</div>'}
let toastTimer;function toast(text){$('toast').textContent=text;$('toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').classList.remove('show'),3000)}
function selectContact(id,showList=false){
 if(active!==id){$('message-input').value='';resizeInput();$('messages').innerHTML=''}
 active=id;
 workspace.classList.toggle('mobile-list',showList);
 renderAll();
}
function renderList(){let q=$('search').value.toLowerCase();let contacts=state.contacts.filter(c=>!c.cleared||c.id===active);contacts=contacts.filter(c=>c.name.toLowerCase().includes(q)||c.username.includes(q)||(languages[c.lang]||c.lang).toLowerCase().includes(q));if(filter==='recent')contacts=contacts.filter(c=>(state.conversations[c.id]||[]).length).sort((a,b)=>(state.conversations[b.id]?.at(-1)?.ts||0)-(state.conversations[a.id]?.at(-1)?.ts||0));$('conversation-list').innerHTML=contacts.map(c=>{let m=state.conversations[c.id]?.at(-1), preview=messagePreview(m,c);return '<button class="contact '+(c.id===active?'active':'')+'" data-contact="'+esc(c.id)+'">'+avatarHtml(c)+'<div class="contact-main"><span class="contact-name">'+esc(c.name)+'</span><span class="contact-preview">'+esc(preview)+'</span></div><div class="contact-end"><span class="contact-time">'+esc(m?.time||'New')+'</span><span class="lang-badge">'+esc(c.lang==='hi-Latn'?'HIN':c.lang.toUpperCase())+'</span></div></button>'}).join('')||'<p class="empty-state">No matching conversations.</p>';document.querySelectorAll('[data-contact]').forEach(b=>{
 const id=b.dataset.contact;
 b.onclick=()=>selectContact(id);
 const message=state.conversations[id]?.at(-1);
 const peer=state.contacts.find(c=>c.id===id);
 if(message&&initialTranslation(message,peer,viewer().lang).status==='pending'){
   getTranslation(message,viewer().lang,peer).then(result=>{
     if(b.isConnected)b.querySelector('.contact-preview').textContent=result.text;
   });
 }
})}
const online=createOnlineTranslator(async (text,source,target)=>{
 if(!canTranslatePair(source,target)||source===target)return null;
 const translator=await browserTranslator(source,target);
 return translator?translator.translate(text):null;
});
function canTranslatePair(source,target){
 return 'Translator' in window && ![source,target].includes('hi-Latn');
}
// Hindi profiles can also type English. Known Hinglish phrases are resolved locally first.
function browserSource(text,source){
 if(alreadyHinglish(text)||/[\u0900-\u097f]/.test(text)&&!['mr','ne'].includes(source))return 'hi';
 if(source==='hi'&&/[a-z]/i.test(text)&&!/[\u0900-\u097f]/.test(text))return 'en';
 return source;
}
function modelSource(source,target){
 const history=state.conversations[active]||[];
 for(let i=history.length-1;i>=0;i--){
   const message=history[i],lang=browserSource(message.text,message.lang);
   if(lang!==target&&canTranslatePair(lang,target)&&!translators.has(lang+':'+target)
      &&!localTranslation(message.text,lang,target))return lang;
 }
 return source===target&&target==='hi'?'en':source;
}
function messagePreview(message,peer){
 if(!message)return 'Start a conversation';
 return initialTranslation(message,peer,viewer().lang).text;
}
function canUseGoogle(message,peer){
 return peer?.translationConsent===1&&(peer.onlineTranslation||(peer.translateOwn&&message.from===viewerId()));
}
function initialTranslation(message,peer,target){
 const local=localTranslation(message.text,message.lang,target);
 if(local?.status==='phrase'||local?.status==='hinglish'||local?.status==='english'||!/[\p{L}]/u.test(message.text))return local;
 if(canUseGoogle(message,peer)){
   const text=online.peek(peer.id,message.text,target);
   if(text&&(!state.offlineTranslation||text.trim()!==message.text.trim()))return {text,status:'online'};
   return {text:message.text,status:'pending'};
 }
 if(state.offlineTranslation&&local?.status==='same')
   return {text:message.text,status:'pending'};
 return local||{text:message.text,status:'pending'};
}
// Resolve common chat constructions locally even when providers are unavailable.
const chatAdjectives=[
 ['glt|galat|galath','गलत','wrong','galat'],
 ['sahi|shi','सही','right','sahi'],
 ['thik|theek|thk','ठीक','fine','theek'],
 ['khush|khus','खुश','happy','khush'],
 ['udas|udaas','उदास','sad','udaas'],
 ['naraz|naraaz','नाराज़','upset','naraz'],
 ['pareshan|preshaan|pareshaan','परेशान','worried','pareshan'],
 ['busy|vyast','व्यस्त','busy','busy'],
 ['pagal|pagl','पागल','crazy','pagal']
];
function chatPhrase(text,target){
 if(!['hi','hi-Latn','en'].includes(target))return null;
 const key=text.trim().toLowerCase().replace(/[?!.।]+$/,'').replace(/\s+/g,' ');
 const question=key.match(/^what do (?:you|u) know about (me|us|them|him|her|this|that|it)$/);
 if(question&&target!=='en'){
   const topics={me:['मेरे','mere'],us:['हमारे','hamare'],them:['उनके','unke'],
     him:['उसके','uske'],her:['उसके','uske'],this:['इसके','iske'],that:['उसके','uske'],it:['इसके','iske']};
   const topic=topics[question[1]];
   return target==='hi'?'तुम '+topic[0]+' बारे में क्या जानते हो?':'Tum '+topic[1]+' baare mein kya jaante ho?';
 }
 const statement=key.match(/^(tum|tm|तुम|aap|ap|आप|main|mai|मैं|hum|ham|हम) (?:(nahi|nhi|nahin|नहीं) )?(\S+)(?: (nahi|nhi|nahin|नहीं))? (ho|हो|hai|hain|h|है|हैं|hu|hun|hoon|हूँ)$/);
 if(!statement||statement[2]&&statement[4])return null;
 const adjective=chatAdjectives.find(([aliases,hi])=>hi===statement[3]||aliases.split('|').includes(statement[3]));
 if(!adjective)return null;
 const subject=statement[1],negative=statement[2]||statement[4];
 const [hi,verb,en,roman,end]=['main','mai','मैं'].includes(subject)?['मैं','हूँ','I am','Main','hoon']:
   ['hum','ham','हम'].includes(subject)?['हम','हैं','We are','Hum','hain']:
   ['aap','ap','आप'].includes(subject)?['आप','हैं','You are','Aap','hain']:['तुम','हो','You are','Tum','ho'];
 const punctuation=text.trim().match(/[?!.।]+$/)?.[0]||'';
 if(target==='en')return en+(negative?' not ':' ')+adjective[2]+punctuation.replace(/।/g,'.');
 if(target==='hi')return hi+' '+adjective[1]+(negative?' नहीं ':' ')+verb+punctuation;
 return roman+' '+adjective[3]+(negative?' nahi ':' ')+end+punctuation;
}
// The saved language may be the sender's UI preference. Require Hindi words
// in the actual message before skipping translation to Roman Hindi.
const hindiMarkers=new Set(('tum tm aap tumhe tumhara tumhare tumhari mujhe mjhe muje maine '+
 'hum ham kya kyu kyun kyon kaise kaisi kahan kaha kab kitna kitni kis uske unke mere '+
 'ghar ghr kal aaj abhi nahi nhi nahin haan hai hain hoon hu kar kr karna krna rahe rhe '+
 'raha rha rahi rhi gaya gayi gaye gye jaana jana aana wala wali chahiye bahut bohot '+
 'bhi aur batao btao kuch thik theek dost yaar samajh pagal pagl baat milna').split(' '));
function alreadyHinglish(text){
 const body=text.replace(/https?:\/\/\S+|www\.\S+|[@#]\S+/gi,' ');
 if(/\p{L}/u.test(body.replace(/[a-z]/gi,'')))return false;
 const words=body.toLowerCase().match(/[a-z]+/g)||[];
 const markers=new Set(words.filter(w=>hindiMarkers.has(w)));
 return (markers.size>=2||markers.size===1&&words.some(w=>/^(ho|tha|thi|mein|h|hun)$/.test(w)))
   && markers.size*5>=words.length;
}
const englishMarkers=new Set(('i am you he she we they your our their his her them my what where when '+
 'why how which who do does did have has had is are was were can could would will should '+
 'with from for about this that these those know please not want need there on and the').split(' '));
function alreadyEnglish(text){
 const body=text.replace(/https?:\/\/\S+|www\.\S+|[@#]\S+/gi,' ');
 if(/\p{L}/u.test(body.replace(/[a-z]/gi,'')))return false;
 const words=body.toLowerCase().match(/[a-z]+/g)||[];
 if(words.some(w=>hindiMarkers.has(w)))return false;
 return new Set(words.filter(w=>englishMarkers.has(w))).size>=2;
}
function localTranslation(text,source,target){
 const chat=chatPhrase(text,target);
 if(chat)return {text:chat,status:'phrase'};
 const word=text.match(/^(\s*)([\p{L}\p{M}]+)([.!?,।…]*\s*)$/u);
 if(word){
   const translated=glossary.get(norm(word[2]))?.[target];
   if(translated)return {text:norm(translated)===norm(word[2])?text:word[1]+translated+word[3],status:'phrase'};
 }
 const match=phraseIndex.get(phraseKey(text));
 if(match&&codes.includes(target))return {text:match.lang===target?text:match.row[codes.indexOf(target)],status:'phrase'};
 if(match)source=match.lang||'en';
 if(target==='hi-Latn'&&alreadyHinglish(text))return {text,status:'hinglish'};
 if(target==='en'&&alreadyEnglish(text))return {text,status:'english'};
 source=browserSource(text,source);
 if(source===target||!/[\p{L}]/u.test(text))return {text,status:'same'};
 return cache.get(JSON.stringify([text,source,target]));
}
const preparing=new Map();
async function browserTranslator(source,target){
 const pair=source+':'+target,options={sourceLanguage:source,targetLanguage:target};
 if(!translators.has(pair)){
   if(!preparing.has(pair)){
     const ready=Translator.availability(options).then(async status=>{
       if(status==='available')translators.set(pair,await Translator.create(options));
     });
     preparing.set(pair,ready.finally(()=>preparing.delete(pair)));
   }
   await preparing.get(pair);
 }
 return translators.get(pair);
}
const localJobs=new Map();
let localQueue=Promise.resolve();
async function translateOnServer(message,target){
 const account=viewerId(),key=JSON.stringify([account,message.id,target,message.text]);
 if(!localJobs.has(key)){
   const job=localQueue.then(async()=>{
     if(state?.me.id!==account||state.me.lang!==target)return null;
     const data=await api('translate-local',{message:message.id});
     return data.target&&data.target!==target?null:data.result;
   }).catch(()=>null);
   localQueue=job;
   localJobs.set(key,job);
   job.then(result=>{
     if(!result)localJobs.delete(key);
     if(localJobs.size>512)localJobs.delete(localJobs.keys().next().value);
   });
 }
 return localJobs.get(key);
}
async function getTranslation(message,target,peer){
 let {text,lang:source}=message;
 const local=localTranslation(text,source,target);
 if(/[\p{L}]/u.test(text)){
   const request=canUseGoogle(message,peer)&&online.lookup(peer.id,text,target);
   if(request){
     const translated=await request;
     if(translated&&(!state.offlineTranslation||translated.trim()!==text.trim())){
       return {text:translated,status:'online'};
     }
     // The stored language can be the sender's preference, not the typed language.
     if(local?.status==='same'&&!state.offlineTranslation)return {text,status:'unavailable'};
   }
 }
 if(local&&local.status!=='same')return local;
 if(state.offlineTranslation){
   const translated=await translateOnServer(message,target);
   if(translated)return {text:translated,status:'offline'};
 }
 if(local)return local;
 source=browserSource(text,source);
 if(canTranslatePair(source,target)){
   try{
     const translator=await browserTranslator(source,target);
     if(translator){
       const translated=await translator.translate(text);
       if(!translated.trim()||translated.trim()===text.trim())return {text,status:'unavailable'};
       const result={text:translated,status:'browser'};
       cache.set(JSON.stringify([text,source,target]),result);
       return result;
     }
   }catch{
     // Keep the original visible with a translation action.
   }
 }
 return {text,status:'unavailable'};
}
function messageRow(m,result){
 const outgoing=m.from===viewerId(),p=outgoing?viewer():partner();
 const unavailable=['unavailable','pending'].includes(result.status),content=esc(result.text);
 const status=['Sent','Delivered','Seen'][m.receipt||0];
 const ticks=outgoing?'<span class="receipt" aria-label="'+status+'" title="'+status+'">'+svg(m.receipt?'check':'single')+(m.receipt===2?'Seen':'')+'</span>':'';
 return '<div data-message="'+esc(m.id)+'" class="message-row '+(outgoing?'outgoing':'incoming')+'">'+(!outgoing?avatarHtml(p,'msg-avatar'):'')+'<div class="message-content"><div class="bubble" dir="auto" lang="'+esc(viewer().lang)+'"'+(unavailable?' data-unavailable':'')+'>'+content+'</div><div class="msg-meta"><time datetime="'+new Date(m.ts).toISOString()+'">'+esc(m.time)+'</time>'+ticks+'</div></div></div>';
}
async function renderMessages(){const count=++renderCounter, list=state.conversations[active]||[], target=viewer().lang;const container=$('messages');if(!list.length){container.innerHTML='<div class="empty-chat"><strong>Start a conversation</strong>Send a message to see it in the recipient’s language.</div>';return}
 const bottom=container.scrollHeight-container.scrollTop-container.clientHeight<100;
 if(container.lang!==target){
   container.replaceChildren();
   container.lang=target;
 }
 const peer=partner();
 const results=list.map(m=>initialTranslation(m,peer,target));
 const contact=[...document.querySelectorAll('[data-contact]')].find(b=>b.dataset.contact===active);
 if(contact)contact.querySelector('.contact-preview').textContent=results.at(-1).text;
 container.innerHTML=list.map((m,i)=>(m.day!==list[i-1]?.day?'<div class="day">'+esc(m.day)+'</div>':'')+messageRow(m,results[i])).join('');
 if(bottom)container.scrollTop=container.scrollHeight;
 // Resolve newest messages first. A slow translation must not block the chat.
 const bubbles=container.querySelectorAll('.bubble');
 for(let i=list.length-1;i>=0;i--){
   if(results[i].status!=='pending')continue;
   const m=list[i];
   getTranslation(m,target,peer).then(result=>{
     if(count!==renderCounter||!bubbles[i].isConnected)return;
     const atEnd=container.scrollHeight-container.scrollTop-container.clientHeight<100;
     bubbles[i].textContent=result.text;
     bubbles[i].removeAttribute('data-unavailable');
     bubbles[i].lang=result.status==='unavailable'?m.lang:target;
     if(result.status==='unavailable'){
       const action=document.createElement('button');
       action.className='translation-action';
       const enabled=canUseGoogle(m,peer);
       action.textContent=enabled?'Retry translation':
         peer.translationConsent===1&&m.from!==viewerId()?'Waiting for '+peer.name+' to approve':
         m.from===viewerId()?'Translate my messages':'Set up translation';
       action.onclick=()=>{
         if(!enabled){$('online-translation').click();return}
         online.retry(peer.id,m.text);
         renderMessages();
       };
       bubbles[i].after(action);
     }
     if(i===list.length-1&&contact?.isConnected)contact.querySelector('.contact-preview').textContent=result.text;
     if(atEnd)container.scrollTop=container.scrollHeight;
     scheduleReceipts();
   });
 }
 scheduleReceipts();
}
let receiptTimer, checkingReceipts=false;
function scheduleReceipts(){
 clearTimeout(receiptTimer);
 receiptTimer=setTimeout(checkReceipts,250);
}
function visibleMessages(){
 const ids=new Set();
 if(document.visibilityState!=='visible'||!document.hasFocus()||modal.open||
    (innerWidth<=950&&workspace.classList.contains('show-details')))return ids;
 const box=$('messages').getBoundingClientRect();
 if(!box.height||!box.width)return ids;
 for(const row of $('messages').querySelectorAll('.incoming[data-message]')){
   if(row.querySelector('[data-unavailable]'))continue;
   const rect=row.querySelector('.bubble').getBoundingClientRect();
   const visible=Math.min(rect.bottom,box.bottom)-Math.max(rect.top,box.top);
   if(rect.height&&visible>=Math.min(rect.height,box.height)*0.6)ids.add(Number(row.dataset.message));
 }
 return ids;
}
async function checkReceipts(){
 if(!state||checkingReceipts)return;
 checkingReceipts=true;
 try{
   const visible=visibleMessages();
   for(const [contact,list] of Object.entries(state.conversations)){
     const pending=[[],[],[]];
     for(const m of list){
       if(m.from!==contact)continue;
       const level=contact===active&&visible.has(m.id)?2:1;
       if((m.receipt||0)<level)pending[level].push(m);
     }
     for(const level of [2,1]){
       const batch=pending[level].slice(0,300);
       if(!batch.length)continue;
       await api('receipt',{contact,level,ids:batch.map(m=>m.id)});
       for(const m of batch)m.receipt=level;
     }
   }
 }catch{
   // The next successful poll retries unacknowledged messages.
 }finally{checkingReceipts=false}
}
$('messages').addEventListener('scroll',scheduleReceipts,{passive:true});
window.addEventListener('focus',scheduleReceipts);
window.addEventListener('resize',scheduleReceipts);
document.addEventListener('visibilitychange',scheduleReceipts);
function renderDetails(){const me=viewer(),other=partner();setAvatar($('chat-avatar'),other);setAvatar($('detail-avatar'),other);setAvatar($('settings-button'),me);$('chat-name').textContent=state.contacts.some(c=>c.id!==other.id&&c.name===other.name)?other.name+' · '+other.username:other.name;$('detail-name').textContent=other.name;$('header-language-label').textContent=languages[me.lang]||me.lang;
 $('partner-lang-label').textContent=other.name.split(' ')[0]+"’s language";
 $('partner-language').replaceChildren(new Option(languages[other.lang]||other.lang,other.lang));
 if($('my-language').dataset.current!==me.lang){
   $('my-language').dataset.current=me.lang;
   $('language-search').value='';
   fillLanguagePicker();
 }
 const source=modelSource(other.lang,me.lang);
 const prompt=$('translate-prompt');
 prompt.hidden=other.onlineTranslation||other.translationConsent===0||other.translateOwn;
 prompt.textContent=other.translationConsent===1?'Translate my messages now · No need to wait for '+other.name:
   other.translationRequested?other.name+' wants to translate this chat · Review request':
   'Translate all messages into '+(languages[me.lang]||me.lang)+' · Set up Google translation';
 $('online-translation').textContent=other.onlineTranslation?'Google translation · On':
   other.translateOwn?'Google translation · My messages':other.translationConsent===1?'Translate my messages':'Set up Google translation';
 const available=source!==me.lang&&canTranslatePair(source,me.lang);
 const translatorReady=translators.has(source+':'+me.lang);
 $('enable-translator').hidden=!available||translatorReady;
 $('translation-mode').innerHTML=svg('info')+(other.onlineTranslation?'Google detects the language of new and older messages in this chat.':
   other.translateOwn?'Your messages translate automatically. Incoming messages need the sender’s approval.':
   other.translationConsent===1?'You can translate your own messages while you wait for approval.':
   state.offlineTranslation?'Local translation is on for supported languages. Google translation is optional.':
   translatorReady?'Browser translation is ready.':'Allow online translation for more messages, or use local phrases and supported browser models.');

}
function renderPhrases(){
 const lang=viewer().lang;
 $('phrase-toggle').hidden=!codes.includes(lang);
 if(!codes.includes(lang)){
   $('quick-phrases').replaceChildren();
   $('quick-phrases').classList.add('hidden');
   return;
 }
 let list=[0,1,3,5].map(i=>phrases[i][codes.indexOf(lang)]);$('quick-phrases').innerHTML=list.map(p=>'<button type="button" class="phrase" data-text="'+esc(p)+'">'+esc(p)+'</button>').join('');$('quick-phrases').classList.toggle('hidden',!showPhrases);document.querySelectorAll('.phrase').forEach(b=>b.onclick=()=>{$('message-input').value=b.dataset.text;$('message-input').focus();resizeInput()})}
function renderAll(){
 renderList();
 setAvatar($('settings-button'),viewer());
 $('requests').textContent='Contacts'+(state.requests.length?' ('+state.requests.length+')':'');
 workspace.classList.toggle('no-contact',!active);
 $('chat').hidden=!active;
 $('details').hidden=!active;
 $('start').hidden=!!active;
 if(active){renderDetails();renderPhrases();renderMessages()}
 else {renderCounter++;workspace.classList.add('mobile-list');closeDetails()}
}
function detect(text,selected){
 if(/[\u0900-\u097f]/.test(text))return 'hi';
 return phraseIndex.get(phraseKey(text))?.lang||selected;
}
async function send(){
 const input=$('message-input'),value=input.value.trim(),cid=active;
 if(!value||!cid||$('send-button').disabled)return;
 $('send-button').disabled=true;
 try{
   await api('send',{contact:cid,text:value,lang:detect(value,viewer().lang)});
   if(active===cid&&input.value.trim()===value){input.value='';resizeInput();input.focus()}
   await refresh();
   if(active===cid)$('messages').scrollTop=$('messages').scrollHeight;
 }catch(e){toast(e.message)}finally{$('send-button').disabled=false}
}
function resizeInput(){let input=$('message-input');input.style.height='auto';input.style.height=Math.min(input.scrollHeight,115)+'px'}
$('composer').addEventListener('submit',e=>{e.preventDefault();send()});$('message-input').addEventListener('input',resizeInput);$('message-input').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send()}});
$('search').addEventListener('input',renderList);document.querySelectorAll('.tab[data-filter]').forEach(b=>b.onclick=()=>{filter=b.dataset.filter;document.querySelectorAll('.tab[data-filter]').forEach(t=>t.classList.toggle('active',t===b));renderList()});
function save(patch){
 const {name,lang}=viewer();
 return update('profile',{name,lang,auto:true,original:false,...patch});
}
$('my-language').onchange=async e=>{
 const lang=e.target.value,peer=active;
 if(!lang)return;
 const ok=await save({lang});
 if(!ok){fillLanguagePicker();return}
 if(!state.offlineTranslation&&peer===active&&partner()?.translationConsent==null)$('translate-prompt').click();
};
$('translate-prompt').onclick=$('online-translation').onclick=()=>{
 const peer=partner(),allowed=peer.translationConsent===1,enable=!peer.onlineTranslation&&!peer.translateOwn;
 showModal(enable?'Translate my messages?':'Google translation',`
   <p>${peer.onlineTranslation?'Translation is on for both sides.':'Google can detect and translate what you write without waiting for '+esc(peer.name)+'.'}</p>
   <p>Chat with <strong>${esc(peer.name)}</strong> · Read in ${esc(languages[viewer().lang]||viewer().lang)}</p>
   <p>Allowing this sends your past and future messages in this chat to Google for translation through the server or browser. If both people allow translation, both sides of the conversation can be translated, including previews. Browser requests also share your IP address with Google. Avoid sharing sensitive details.</p>
   <p>Turn off online translation to stop sharing your messages. Local translation will still work where supported.</p>
   ${enable?'<button class="modal-action" id="allow-translation">Allow Google translation</button>':''}
   <button class="secondary-btn" id="local-only">${allowed?'Turn off online translation':'Keep translation on device'}</button>`);
 const choose=async allow=>{
   if(!allow)online.revoke(peer.id);
   const buttons=modal.querySelectorAll('#allow-translation,#local-only');
   buttons.forEach(b=>b.disabled=true);
   if(!await update('translation-consent',{contact:peer.id,allow,own:allow}))buttons.forEach(b=>b.disabled=false);
 };
 if(enable)$('allow-translation').onclick=()=>choose(true);
 $('local-only').onclick=()=>choose(false);
};
$('enable-translator').onclick=async()=>{const b=$('enable-translator'),target=viewer().lang,source=modelSource(partner().lang,target);if(source===target||!canTranslatePair(source,target))return;b.disabled=true;b.textContent='Preparing translation…';try{const avail=await Translator.availability({sourceLanguage:source,targetLanguage:target});if(avail==='unavailable'){toast('This language pair is not available on your device.');return}const translator=await Translator.create({sourceLanguage:source,targetLanguage:target,monitor(m){m.addEventListener('downloadprogress',e=>{b.textContent='Downloading language model '+Math.round(e.loaded*100)+'%'})}});translators.set(source+':'+target,translator);renderAll();toast('Browser translation is ready')}catch(err){toast('Could not enable translation. Common phrases still work.')}finally{b.disabled=false;b.innerHTML=svg('language')+' Enable browser translation';renderDetails()}};
function showDetails(){if(!active)return openSettings();let w=document.querySelector('.workspace');w.classList.remove('hide-details');w.classList.add('show-details')}
function closeDetails(){let w=document.querySelector('.workspace');w.classList.add('hide-details');w.classList.remove('show-details')}
['header-language','nav-language'].forEach(id=>$(id).onclick=showDetails);$('close-details').onclick=closeDetails;
$('mobile-back').onclick=()=>{document.querySelector('.workspace').classList.add('mobile-list');closeDetails()};$('nav-chat').onclick=()=>{if(!active)return state.contacts.length?openFriends():openContacts();document.querySelector('.workspace').classList.remove('mobile-list');filter='all';renderList()};
$('phrase-toggle').onclick=()=>{showPhrases=!showPhrases;renderPhrases()};
let modal=$('modal');function showModal(title,html){$('modal-title').textContent=title;$('modal-content').className='modal-content';$('modal-content').innerHTML=html+'<p id="modal-error" role="alert"></p>';modal.showModal();fillIcons(modal)}
$('modal-close').onclick=()=>modal.close();modal.addEventListener('click',e=>{if(e.target===modal)modal.close()});
function deleteOptions(event){
 const item=event.target.closest('[data-message],[data-contact]');
 if(!item||!state)return;
 const contact=item.dataset.contact||active;
 const list=state.conversations[contact]||[];
 const chat=!!item.dataset.contact;
 const selection=chat?list:list.filter(m=>String(m.id)===item.dataset.message);
 if(!selection.length)return;
 event.preventDefault();
 const id=selection.at(-1).id;
 const name=state.contacts.find(c=>c.id===contact).name;
 const canRemove=selection.some(m=>m.from===viewerId());
 showModal(chat?'Delete chat with '+name+'?':'Delete message?',`
   <div class="delete-options">
     <button data-delete="me">Delete for me</button>
     ${canRemove?'<button data-delete="everyone">Delete for everyone</button>':''}
     <button id="cancel-delete">Cancel</button>
   </div>`);
 $('cancel-delete').onclick=()=>modal.close();
 modal.querySelectorAll('[data-delete]').forEach(button=>button.onclick=()=>{
   const scope=button.dataset.delete;
   const detail=scope==='everyone'
     ?(chat?'Your sent messages will disappear for both of you. Messages you received will stay.':'This message will disappear for both of you.')
     :(chat?'Only your copy of this chat will be cleared. You can start again from Friends.':'Only your copy of this message will be removed.');
   showModal(button.textContent+'?',`<p>${detail}</p><div class="delete-options"><button id="delete-confirm">Delete</button><button id="delete-cancel">Cancel</button></div>`);
   $('delete-cancel').onclick=()=>modal.close();
   const confirm=$('delete-confirm');
   confirm.onclick=async()=>{
     confirm.disabled=true;
     if(await update('delete',{contact,id,scope,target:chat?'chat':'message'}))cache.clear();
     else confirm.disabled=false;
   };
 });
}
$('messages').addEventListener('contextmenu',deleteOptions);
$('conversation-list').addEventListener('contextmenu',deleteOptions);

const start=document.createElement('section');
start.id='start';
start.className='empty-chat';
start.innerHTML='<strong>Who would you like to talk to?</strong>Invite a friend using their username.<br><button class="modal-action">Open Friends</button>';
start.querySelector('button').onclick=openFriends;
workspace.append(start);

async function api(path,body={}){
 const response=await fetch('/api/'+path,{
   method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({...body,account:state?.me.id})
 });
 const result=await response.json();
 if(response.status===401&&path==='state'){
   if(state){online.sync(null);location.reload()}
   $('welcome').hidden=false;
   $('guest-nav').hidden=false;
   return {};
 }
 if(!response.ok)throw new Error(result.error||'Could not complete request.');
 return result;
}

let generation=0;
async function refresh(){
 const seq=++generation;
 try{
   const next=await api('state',{version:state?.version});
   if(seq!==generation)return;
   if(state)$('status').textContent=viewer().username;
   if(!next.me){if(state)scheduleReceipts();return}
   next.me.color=['#d9eef4','#256e88'];
   for(const c of next.contacts){
     c.color=['#e4dbf6','#705a9e'];
     for(const m of next.conversations[c.id]){
       const date=new Date(m.ts);
       m.time=date.toLocaleTimeString(undefined,{hour:'numeric',minute:'2-digit'});
       m.day=date.toLocaleDateString([],{dateStyle:'medium'});
     }
   }
   const latest=c=>next.conversations[c.id].at(-1)?.ts||0;
   next.contacts.sort((a,b)=>latest(b)-latest(a));
   const justCleared=next.contacts.find(c=>c.id===active)?.cleared&&!partner()?.cleared;
   const keepList=!state||workspace.classList.contains('mobile-list');
   state=next;
   online.sync(state);
   window.dispatchEvent(new Event('chat-state'));
   workspace.hidden=false;
   $('welcome').hidden=true;
   $('guest-nav').hidden=true;
   if(location.hash)history.replaceState(null,'',location.pathname);
   document.querySelector('.top-actions').hidden=false;
   $('status').textContent=viewer().username;
   if(!partner()||justCleared)selectContact(state.contacts.find(c=>!c.cleared)?.id,
     keepList&&getComputedStyle($('nav-chat').parentElement).display==='none');
   else renderAll();
   if(modal.open&&$('friends-panel'))renderFriends();
   if(modal.open&&$('friends-requests'))renderRequests();
 }catch(e){
   if(state)$('status').textContent='Reconnecting...';
   else {$('welcome').hidden=$('guest-nav').hidden=false;$('auth-error').textContent='Cannot connect to the chat server.'}
   console.error(e);
 }
}
async function update(action,body){
 try{
   await api(action,body);
   modal.close();
   await refresh();
   return true;
 }catch(e){
   if(modal.open)$('modal-error').textContent=e.message;
   else {toast(e.message);renderAll()}
   return false;
 }
}
function friendIdentity(person){
 const language=languages[person.lang]||person.lang;
 return '<span class="avatar" aria-hidden="true">'+esc(initials(person.name))+'</span>'+
   '<span class="friend-info"><strong>'+esc(person.name)+'</strong><span>'+esc(person.username)+'</span></span>'+
   '<span class="friend-language">'+esc(language)+'</span>';
}
function openFriend(id){
 if(!state.contacts.some(c=>c.id===id))return;
 if(modal.open)modal.close();
 $('search').value='';
 filter='all';
 document.querySelectorAll('.tab[data-filter]').forEach(b=>b.classList.toggle('active',b.dataset.filter===filter));
 closeDetails();
 selectContact(id);
 $('message-input').focus();
}
function renderFriends(){
 const people=state.contacts;
 $('friend-count').textContent=people.length;
 const query=$('friend-search').value.trim().toLowerCase();
 const matches=people.filter(c=>[c.name,c.username,languages[c.lang]||c.lang].some(v=>v.toLowerCase().includes(query)))
   .sort((a,b)=>a.name.localeCompare(b.name)||a.username.localeCompare(b.username));
 const rows=matches.map(c=>'<button class="friend-row" data-friend="'+esc(c.id)+'" title="Open chat with '+esc(c.username)+'">'+
   friendIdentity(c)+svg('chat')+'</button>').join('');
 const list=$('friend-list');
 list.innerHTML=rows||'<p class="empty-state">'+(people.length?'No matching friends.':'Accepted friends will appear here. Open Contacts to send a friend request.')+'</p>';
 list.querySelectorAll('[data-friend]').forEach(b=>b.onclick=()=>openFriend(b.dataset.friend));
}
function openFriends(){
 showModal('Friends',`
   <section id="friends-panel">
     <div class="friend-search">${svg('search')}<input type="search" id="friend-search" autocomplete="off" aria-label="Search friends" placeholder="Search by name or @username"></div>
     <h3>My friends (<span id="friend-count"></span>)</h3>
     <div id="friend-list"></div>
   </section>`);
 $('friend-search').oninput=renderFriends;
 renderFriends();
}
function renderRequests(){
 const box=$('friends-requests');
 box.innerHTML='<h3>Incoming requests</h3>'+(state.requests.map(c=>
   '<div class="friend-request"><strong>'+esc(c.username)+'</strong>'+
   '<button data-action="accept" data-user="'+esc(c.id)+'">Accept</button></div>'
 ).join('')||'<p>No new requests.</p>');
 box.querySelectorAll('[data-action="accept"]').forEach(b=>b.onclick=async()=>{
   const user=b.dataset.user;
   b.disabled=true;
   if(await update('accept',{contact:user}))openFriend(user);
   else b.disabled=false;
 });
}
function openContacts(){
 showModal('Contacts',`
   <form id="invite-form">
     <p>Your username is <strong>${esc(viewer().username)}</strong>. Share it with someone you know.</p>
     <label for="peer">Invite by username</label>
     <input id="peer" required maxlength="25" placeholder="@username" autocomplete="off" autocapitalize="none">
     <button class="modal-action">Send invitation</button>
     <p id="invite-result" role="status"></p>
   </form>
   <div id="friends-requests"></div>`);
 renderRequests();
 const panel=$('invite-form');
 $('invite-form').onsubmit=async e=>{
   e.preventDefault();
   const button=e.currentTarget.querySelector('button');
   button.disabled=true;
   try{
     const contact=$('peer').value.trim();
     $('modal-error').textContent=$('invite-result').textContent='';
     await api('invite',{contact});
     await refresh();
     if(panel.isConnected&&modal.open){
       $('peer').value='';
       $('invite-result').textContent='Request sent to '+contact;
     }
   }catch(error){if(panel.isConnected)$('modal-error').textContent=error.message}
   finally{button.disabled=false}
 };

}
$('friends-open').onclick=$('nav-friends').onclick=openFriends;
$('requests').onclick=$('nav-contacts').onclick=openContacts;
$('block').onclick=()=>{
 const contact=active;
 showModal('Block '+partner().username+'?', '<p>This permanently hides this conversation for both users and prevents future invitations. Messages remain on the server.</p><button id="confirm" class="modal-action">Block contact</button>');
 $('confirm').onclick=()=>update('block',{contact});
};
function openSettings(){
 showModal('Edit profile',`
   <form id="profile-form">
     <label>Username<input id="profile-username" required minlength="3" maxlength="24" pattern="[A-Za-z0-9_]{3,24}" title="3 to 24 letters, digits or underscores" autocapitalize="none" spellcheck="false"></label>
     <label>Display name<input id="profile-name" required maxlength="35"></label>
     <label>Preferred language<select id="profile-language">${options()}</select></label>
     <button class="modal-action">Save changes</button>
   </form><button id="logout" class="secondary-btn">Sign out</button>`);
 $('profile-username').value=viewer().username.slice(1);
 $('profile-name').value=viewer().name;
 $('profile-language').value=viewer().lang;
 $('profile-form').onsubmit=e=>{e.preventDefault();save({username:$('profile-username').value,name:$('profile-name').value,lang:$('profile-language').value||viewer().lang})};
 $('logout').onclick=async()=>{
   online.sync(null);
   try{await api('logout');location.reload()}catch(e){$('modal-error').textContent=e.message}
 };
}
$('settings-button').onclick=$('nav-settings').onclick=openSettings;
$('nav-help').onclick=()=>showModal('How TransLingo works','<p>Open Contacts to send or accept a friend request. Select a profile in Friends to start chatting. Once they accept, you can exchange messages. Each person chooses their own language.</p><p>Common phrases translate locally. Allow Google translation for your own messages or enable a supported browser model. Incoming messages use Google only when both people agree. If a message cannot be translated, you’ll see the original message.</p><p>The server stores messages and profiles. Messages are not end-to-end encrypted.</p>');

const auth=$('auth');
auth.elements.lang.innerHTML=options();
auth.elements.lang.value='en';
const firebaseAuth=document.documentElement.dataset.auth==='firebase';
let action='login';
let legacy=false;
const cooldownKey='translingo-otp-20s';
let otpUntil=Number(sessionStorage.getItem(cooldownKey))||0;
function setupCountdown(button){
 clearInterval(button.timer);
 function tick(){
   const remaining=Math.ceil((otpUntil-Date.now())/1000);
   if(!button.isConnected||remaining<=0){
     clearInterval(button.timer);
     button.disabled=false;
     button.textContent=button.dataset.sent?'Resend OTP':'Send OTP';
     return;
   }
   button.disabled=true;
   button.textContent='Resend in '+remaining+'s';
 }
 button.timer=setInterval(tick,250);
 tick();
}
const otp=auth.elements.otp;
function paintDigits(){
 otp.value=otp.value.replace(/[^0-9]/g,'').slice(0,6);
 Array.from($('digits').children).forEach((slot,i)=>{
   slot.textContent=otp.value[i]||'';
   slot.classList.toggle('current',i===Math.min(otp.value.length,5));
 });
}
otp.oninput=paintDigits;
otp.onclick=()=>otp.setSelectionRange(otp.value.length,otp.value.length);
function verificationStep(show){
 $('verify-step').hidden=$('verify-links').hidden=otp.disabled=!show;
 $('account-fields').hidden=$('auth-intro').hidden=$('mode').hidden=show;
 $('legacy').hidden=firebaseAuth||show||action!=='login';
 $('heading').textContent=show?'Verify your email':action==='login'?'Sign in':action==='register'?'Create account':'Reset password';
 $('submit').textContent=show?'Verify and create account':action==='register'&&!firebaseAuth?'Send OTP':$('heading').textContent;
 $('auth-error').textContent='';
 otp.value='';
 paintDigits();
 if(show){
   $('otp-address').textContent=auth.elements.email.value;
   otp.focus();
 }else if(!firebaseAuth&&action==='register'&&otpUntil>Date.now()){
   setupCountdown($('submit'));
 }
}
$('edit-account').onclick=()=>{
 verificationStep(false);
 auth.elements.email.focus();
};
async function sendOtp(){
 const input=auth.elements.email,button=$('send-otp');
 if(action!=='register'||button.disabled||!input.reportValidity())return;
 button.disabled=true;
 $('submit').disabled=true;
 $('auth-error').textContent='';
 $('mode').disabled=$('edit-account').disabled=true;
 input.readOnly=true;
 $('otp-note').textContent='Sending...';
 try{
   await api('otp',{email:input.value,purpose:'register'});
   otpUntil=Date.now()+20000;
   sessionStorage.setItem(cooldownKey,String(otpUntil));
   button.dataset.sent='yes';
   setupCountdown(button);
   if(action!=='register'||$('auth-card').hidden)return;
   verificationStep(true);
   $('otp-note').textContent='Check your inbox or spam folder. The code expires in 5 minutes.';
 }catch(e){
   button.disabled=false;
   $('otp-note').textContent='';
   $('auth-error').textContent=e.message;
 }finally{
   $('submit').disabled=false;
   if($('verify-step').hidden)$('submit').textContent='Send OTP';
   $('mode').disabled=$('edit-account').disabled=false;
   input.readOnly=false;
 }
}
$('send-otp').onclick=sendOtp;
$('legacy').onclick=()=>authMode(action,!legacy);
function authMode(next,older=false){
 action=next;
 legacy=older;
 const register=next==='register',reset=next==='reset';
 $('email-fields').hidden=auth.elements.email.disabled=legacy||reset;
 $('auth-intro').textContent=register?'We will send a 6-digit verification code to your email.':reset?'Choose your new password.':legacy?'Sign in with your original username and password.':'Sign in with your email and password.';
 auth.elements.otp.value='';
 $('otp-note').textContent='';
 clearInterval($('submit').timer);
 $('submit').disabled=false;
 $('username-field').hidden=auth.elements.username.disabled=!(legacy||register||reset);
 auth.elements.username.required=legacy||register||reset;
 $('legacy').textContent=legacy?'Use email instead':'Older account without email?';
 $('forgot').hidden=next!=='login';
 $('repeat-label').hidden=!reset;
 auth.elements.repeat.required=reset;
 auth.elements.repeat.value=auth.elements.password.value='';
 $('password-label').textContent=reset?'New password':'Password';
 $('extra').hidden=!register;
 auth.elements.name.required=register;
 auth.elements.password.autocomplete=next==='login'?'current-password':'new-password';
 if(firebaseAuth){
   if(register)$('auth-intro').textContent='Verify your email using the link we send, then return here to finish signup.';
   auth.elements.password.minLength=register?10:6;
   auth.elements.password.placeholder=register?'At least 10 characters':'Password';
 }
 verificationStep(false);
 $('mode').textContent=next==='login'?'Create an account':'Back to sign in';
 $('auth-error').textContent='';
}
let resetToken=null;
function guestPage(){
 if(state)return;
 const page=location.hash;
 const contact=page==='#contact-us';
 const home=!contact&&page!=='#sign-in'&&page!=='#sign-up';
 $('contact-page').hidden=!contact;
 $('copy-status').textContent='';
 for(const link of $('guest-nav').querySelectorAll('a')){
   if(link.hash===(home?'':page))link.setAttribute('aria-current','page');
   else link.removeAttribute('aria-current');
 }
 $('guest-nav').hidden=$('welcome').hidden;
 $('landing').hidden=!home;
 $('auth-card').hidden=home||contact;
 $('welcome').scrollTop=0;
 authMode(page==='#sign-up'?'register':'login');
}
function visitGuestPage(hash){
 if(resetToken){location.replace('/'+hash);return}
 history.pushState(null,'',location.pathname+hash);
 guestPage();
}
document.querySelectorAll('#guest-nav a,#welcome a[href^="#"],.brand').forEach(link=>{
 link.onclick=e=>{
   if(state||e.ctrlKey||e.metaKey||e.shiftKey)return;
   e.preventDefault();
   visitGuestPage(link.hash);
 };
});
window.addEventListener('popstate',()=>{if(resetToken)location.reload();else guestPage()});
$('mode').onclick=()=>visitGuestPage(action==='login'?'#sign-up':'#sign-in');

$('copy-email').onclick=async()=>{
 const address=$('contact-address');
 try{
   await navigator.clipboard.writeText(address.textContent);
   $('copy-status').textContent='Email address copied.';
 }catch{
   window.getSelection().selectAllChildren(address);
   $('copy-status').textContent='Use the Copy option on your device to copy the selected address.';
 }
};

// Public examples use only the local phrase list.
const demoLanguage=$('demo-language');
for(const code of selectable)demoLanguage.add(new Option(choices[code],code));
demoLanguage.value='hi';
let replyIndex=1, slideIndex=0;
function demoMessages(){
 const lang=demoLanguage.value;
 const line=document.createElement('p');
 line.lang=lang;
 line.textContent=phrases[0][codes.indexOf(lang)];
 const response=document.createElement('p');
 response.lang=lang;
 response.textContent=phrases[replyIndex][codes.indexOf(lang)];
 const name=document.createElement('small');
 name.textContent='Maya';
 $('demo-messages').replaceChildren(name,line,response);
 document.querySelectorAll('[data-phrase]').forEach(button=>{
   button.textContent=phrases[Number(button.dataset.phrase)][codes.indexOf(lang)];
 });
}
demoLanguage.onchange=demoMessages;
document.querySelectorAll('[data-phrase]').forEach(button=>button.onclick=()=>{
 replyIndex=Number(button.dataset.phrase);
 demoMessages();
});
function demoSlide(){
 const captions=['Chasing the sunset','A quiet morning','Under the stars'];
 $('demo-scene').dataset.scene=slideIndex;
 $('demo-scene').querySelector('strong').textContent=captions[slideIndex];
 $('demo-count').textContent=(slideIndex+1)+' / '+captions.length+' · 24-hour stories';
}
$('demo-prev').onclick=()=>{slideIndex=(slideIndex+2)%3;demoSlide()};
$('demo-next').onclick=()=>{slideIndex=(slideIndex+1)%3;demoSlide()};
function demoTab(stories){
 $('demo-stories').setAttribute('aria-pressed',String(stories));
 $('demo-chat').setAttribute('aria-pressed',String(!stories));
 $('demo-thread').hidden=$('demo-picker').hidden=stories;
 $('demo-slide').hidden=!stories;
 $('demo-status').textContent=stories?'Sample story':'Sample conversation';
}
$('demo-stories').onclick=()=>demoTab(true);
$('demo-chat').onclick=()=>demoTab(false);
$('try-demo').onclick=()=>{
 demoTab(false);
 demoLanguage.selectedIndex=(demoLanguage.selectedIndex+1)%selectable.length;
 demoMessages();
 demoLanguage.focus({preventScroll:true});
 $('preview').scrollIntoView({block:'center'});
};
demoMessages();
demoSlide();
$('forgot').onclick=()=>{
 showModal('Forgot password?',`
   <p>Enter your registered email.${firebaseAuth?'':' The reset link expires in 15 minutes.'}</p>
   <form id="forgot-form">
     <label>Email address<input id="reset-email" type="email" autocomplete="email" required maxlength="254"></label>
     <button class="modal-action" id="email-link">Send reset link</button>
   </form>
   <p id="link-status" role="status"></p>
`);
 const input=$('reset-email'),send=$('email-link'),message=$('link-status'),error=$('modal-error');
 input.value=auth.elements.email.value;
 input.focus();
 $('forgot-form').onsubmit=async event=>{
   event.preventDefault();
   if(send.disabled)return;
   send.disabled=true;
   error.textContent='';
   try{
     await api('forgot',{email:input.value});
     message.textContent='If this email is registered, check your inbox and spam folder.';
     send.textContent='Request submitted';
   }catch(e){error.textContent=e.message;send.disabled=false}
 };
};
function openResetLink(){
 $('auth-card').hidden=false;
 $('landing').hidden=true;
 resetToken=location.hash.slice('#reset='.length);
 history.replaceState(null,'',location.pathname);
 if(!/^[A-Za-z0-9_-]{43}$/.test(resetToken)){
   resetToken=null;
   authMode('login');
   $('auth-error').textContent='Invalid link. Request a new one with Forgot password.';
   return;
 }
 $('welcome').hidden=false;
 authMode('reset');
 $('auth-intro').textContent='Choose a new password of at least 10 characters. This signs you out on all devices.';
 $('username-field').hidden=auth.elements.username.disabled=true;
 auth.elements.password.focus();
}
if(!firebaseAuth&&location.hash.startsWith('#reset='))openResetLink();
else guestPage();
auth.onsubmit=async e=>{
 e.preventDefault();
 if($('submit').disabled)return;
 if(action==='reset'&&auth.elements.password.value!==auth.elements.repeat.value){
   $('auth-error').textContent='Passwords do not match.';
   return;
 }
 if(!firebaseAuth&&action==='register'&&$('verify-step').hidden){
   $('submit').textContent='Sending…';
   await sendOtp();
   return;
 }
 $('submit').disabled=true;
 $('edit-account').disabled=true;
 try{
   const data=Object.fromEntries(new FormData(auth));
   delete data.repeat;
   
   if(resetToken)data.token=resetToken;
   const result=await api(action,data);
   if(firebaseAuth&&result.verifyEmail){
     auth.elements.password.value='';
     $('auth-error').textContent='';
     $('auth-intro').textContent='Check your inbox or spam folder. Open the verification link, then return here and enter your password again.';
     $('submit').textContent=action==='register'?'Finish signup':'Sign in';
     return;
   }
   if(firebaseAuth&&result.needsProfile){
     visitGuestPage('#sign-up');
     auth.elements.email.value=data.email;
     $('auth-intro').textContent='Email verified. Choose a username, enter your current password and complete your profile.';
     $('submit').textContent='Finish signup';
     return;
   }
   auth.reset();
   if(resetToken){
     resetToken=null;
     visitGuestPage('#sign-in');
     toast('Password updated. Sign in with your new password.');
     poll();
     return;
   }
   
   await refresh();
 }catch(e){
   $('auth-error').textContent=e.message;
   if(!otp.disabled){otp.value='';paintDigits();otp.focus()}
 }finally{
   $('edit-account').disabled=false;
   if(firebaseAuth||action!=='register'||!$('verify-step').hidden||otpUntil<=Date.now())$('submit').disabled=false;
 }
};
async function poll(){
 await refresh();
 setTimeout(poll,1800);
}
async function startApp(){
 try{
   const response=await fetch('/languages.json',{cache:'no-store'});
   if(!response.ok)throw new Error('Language list unavailable');
   const names=await response.json();
   Object.assign(languages,names,choices);
   const selected=auth.elements.lang.value;
   auth.elements.lang.innerHTML=options();
   auth.elements.lang.value=selected;
 }catch{
   // Keep the built-in options available if the catalog cannot load.
 }
 if(!resetToken)poll();
}
startApp();
