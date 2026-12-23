const { JSDOM } = require('jsdom');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const catalog=JSON.parse(fs.readFileSync('dist/languages.json','utf8'));
const appSource=`const appFetch=window.fetch;
window.fetch=(url,opts)=>url==='/languages.json'?Promise.resolve({ok:true,json:async()=>(${JSON.stringify(catalog)})}):appFetch(url,opts);
`+['translate','app'].map(name=>fs.readFileSync('dist/'+name+'.js','utf8')).join('\n');

test('registration, invitations, translated messages and replies', async t => {
  const { window } = new JSDOM(fs.readFileSync('dist/index.html','utf8'), {
    url:'http://127.0.0.1:8000/', runScripts:'outside-only'
  });
  t.after(() => window.close());
  const el = id => window.document.getElementById(id);
  const tick = () => new Promise(resolve => setImmediate(resolve));
  el('modal').showModal = function(){this.open=true};
  el('modal').close = function(){this.open=false};
  const peer = {id:'@bob',username:'@bob',name:'Bob',lang:'hi'};
  let data, sent, login, otpRequests=0;
  const receipts=[];
  window.fetch = async (url, options) => {
    const body = JSON.parse(options.body);
    if(url==='/api/state'&&data&&body.version===data.version)
      return {ok:true,status:200,json:async()=>({})};
    if(url==='/api/login')login=body;
    if(url==='/api/forgot')return {ok:true,status:200,json:async()=>({})};
    if(url==='/api/otp')otpRequests++;
    if(url==='/api/otp')return {ok:true,status:200,json:async()=>({})};
    if(url==='/api/register'){
      data={version:1,me:{id:'@alice',username:'@alice',name:body.name,lang:body.lang,auto:1,original:0},
        requests:[peer],pending:[],contacts:[],conversations:{}};
    }
    if(url==='/api/profile'){
      data.version++;
      data.me.username='@'+body.username;
      data.me.name=body.name;
    }
    if(url==='/api/accept'){
      data.version++;
      data.requests=[];
      data.contacts=[peer];
      data.conversations[peer.id]=[{id:1,from:peer.id,lang:'hi',text:'नमस्ते!',ts:Date.now()}];
    }
    if(url==='/api/receipt'){
      receipts.push(body);
      for(const m of data.conversations[body.contact]){
        if(body.ids.includes(m.id))m.receipt=Math.max(m.receipt||0,body.level);
      }
    }
    if(url==='/api/send'){
      data.version++;
      sent=body;
      for(const receipt of [0,1,2]){
        data.conversations[peer.id].push({id:2+receipt,from:'@alice',lang:'en',text:body.text,ts:1700000000000,receipt});
      }
    }
    return {ok:!!data,status:data?200:401,json:async()=>structuredClone(data||{})};
  };
  const {phraseTranslate,detect}=window.eval(appSource+'\n;({phraseTranslate,detect})');
  await tick();
  assert.equal(el('welcome').hidden,false);
  assert.equal(el('auth-card').hidden,true);
  el('contact-us').click();
  assert.equal(window.location.hash,'#contact-us');
  assert.equal(el('contact-page').hidden,false);
  assert.equal(el('landing').hidden,true);
  assert.equal(el('contact-us').getAttribute('aria-current'),'page');
  const address='abind0173@gmail.com';
  assert.equal(el('contact-page').querySelector('.join-link').href,'mailto:'+address+'?subject=TransLingo%20feedback');
  let copied;
  window.navigator.clipboard={writeText:async value=>{copied=value}};
  el('copy-email').click();
  await tick();
  assert.equal(copied,address);
  el('home-link').click();
  assert.equal(el('contact-page').hidden,true);
  assert.equal(el('landing').hidden,false);
  el('demo-language').value='hi-Latn';
  el('demo-language').onchange();
  assert.match(el('demo-messages').textContent,/Namaste! Aap kaise hain/);
  assert.equal(phraseTranslate('Aap kaise hain?', 'en'),'How are you?');
  assert.equal(phraseTranslate('नमस्ते!', 'hi-Latn'),'Namaste!');
  assert.equal(detect('Kal milte hain!', 'en'),'hi-Latn');
  el('demo-language').value='es';
  el('demo-language').onchange();
  assert.match(el('demo-messages').textContent,/Cómo estás/);
  window.document.querySelector('[data-phrase="8"]').click();
  assert.match(el('demo-messages').textContent,/Hasta mañana/);
  el('demo-stories').click();
  assert.equal(el('demo-slide').hidden,false);
  el('demo-next').click();
  assert.match(el('demo-count').textContent,/2 \/ 3/);
  el('demo-chat').click();
  el('guest-nav').lastElementChild.click();
  assert.equal(window.location.hash,'#sign-up');
  assert.equal(el('heading').textContent,'Create account');
  window.document.querySelector('.guest-back').click();
  assert.equal(el('landing').hidden,false);
  el('guest-nav').querySelector('[href="#sign-in"]').click();
  assert.equal(window.location.hash,'#sign-in');
  assert.equal(el('auth-card').hidden,false);
  assert.equal(el('submit').textContent,'Sign in');
  el('auth').elements.email.value='alice@example.com';
  el('auth').elements.password.value='temporary-test';
  el('submit').click();
  await tick();
  assert.equal(login.email,'alice@example.com');
  assert.equal(login.otp,undefined);
  assert.equal(otpRequests,0);
  el('legacy').click();
  assert.equal(el('auth').elements.email.disabled,true);
  assert.equal(el('submit').textContent,'Sign in');
  el('legacy').click();
  el('forgot').click();
  assert.equal(el('reset-email').value,'alice@example.com');
  el('email-link').click();
  await tick();
  assert.match(el('link-status').textContent,/inbox/);
  assert.equal(el('use-code'),null);
  el('modal-close').click();
  el('mode').click();
  const form=el('auth').elements;
  form.email.value='alice@example.com';
  form.username.value='alice';
  form.password.value='temporary-test';
  form.name.value='Alice';
  let clock=100000;
  window.Date.now=()=>clock;
  assert.equal(el('verify-step').hidden,true);
  el('submit').click();
  assert.equal(el('submit').disabled,true);
  await tick();
  assert.equal(el('verify-step').hidden,false);
  assert.equal(el('otp-address').textContent,form.email.value);
  assert.equal(el('send-otp').disabled,true);
  assert.match(el('send-otp').textContent,/20s/);
  assert.match(el('otp-note').textContent,/inbox/);
  clock+=1000;
  await new Promise(resolve=>setTimeout(resolve,300));
  assert.match(el('send-otp').textContent,/19s/);
  clock+=18000;
  await new Promise(resolve=>setTimeout(resolve,300));
  assert.equal(el('send-otp').disabled,true);
  assert.match(el('send-otp').textContent,/1s/);
  clock+=1000;
  await new Promise(resolve=>setTimeout(resolve,300));
  assert.equal(el('send-otp').disabled,false);
  el('send-otp').click();
  await tick();
  assert.match(el('send-otp').textContent,/20s/);
  form.otp.value='012345';
  form.otp.dispatchEvent(new window.Event('input'));
  assert.equal(el('digits').textContent,'012345');
  el('submit').click();
  await tick();
  assert.equal(el('status').textContent,'@alice');
  el('requests').click();
  window.document.querySelector('[data-action=accept]').click();
  await tick();
  assert.match(el('messages').textContent,/Hello!/);
  assert.equal(el('chat-name').textContent,peer.name);
  assert.equal(window.document.querySelector('.contact-name').textContent,peer.name);
  assert.equal(window.document.querySelector('[data-original]'),null);
  assert.equal(window.document.querySelector('.incoming .bubble').textContent,'Hello!');
  const doc=window.document;
  Object.defineProperty(doc,'visibilityState',{value:'visible'});
  doc.hasFocus=()=>false;
  el('messages').getBoundingClientRect=()=>({top:0,bottom:400,height:400,width:320});
  const bubble=doc.querySelector('.incoming .bubble');
  bubble.getBoundingClientRect=()=>({top:10,bottom:60,height:50});
  for(let i=0;i<30&&!receipts.length;i++)await new Promise(resolve=>setTimeout(resolve,50));
  assert.deepEqual(receipts.map(r=>r.level),[1]);
  doc.hasFocus=()=>true;
  bubble.getBoundingClientRect=()=>({top:420,bottom:470,height:50});
  window.dispatchEvent(new window.Event('focus'));
  await new Promise(resolve=>setTimeout(resolve,350));
  assert.equal(receipts.length,1);
  bubble.getBoundingClientRect=()=>({top:10,bottom:60,height:50});
  el('messages').dispatchEvent(new window.Event('scroll'));
  for(let i=0;i<30&&receipts.length<2;i++)await new Promise(resolve=>setTimeout(resolve,50));
  assert.deepEqual(receipts.map(r=>r.level),[1,2]);
  el('message-input').value='Good morning!';
  el('send-button').click();
  await tick();
  assert.deepEqual(sent,{account:'@alice',contact:'@bob',lang:'en',text:'Good morning!'});
  const statuses=[...doc.querySelectorAll('.receipt')];
  assert.deepEqual(statuses.map(el=>el.title),['Sent','Delivered','Seen']);
  assert.equal(statuses[2].textContent,'Seen');
  assert.equal(el('details-toggle'),null);
  assert.equal(el('chat-language'),null);
  const rightClick=selector=>doc.querySelector(selector).dispatchEvent(new window.MouseEvent('contextmenu',{bubbles:true,cancelable:true}));
  rightClick('.incoming .bubble');
  assert.equal(doc.querySelector('[data-delete="everyone"]'),null);
  el('cancel-delete').click();
  rightClick('.outgoing .bubble');
  doc.querySelector('[data-delete="everyone"]').click();
  assert.ok(el('delete-confirm'));
  el('delete-cancel').click();
  rightClick('[data-contact]');
  assert.match(el('modal-title').textContent,/Delete chat/);
  doc.querySelector('[data-delete="me"]').click();
  el('delete-cancel').click();
  assert.equal(el('edit-profile'),null);
  el('settings-button').click();
  assert.equal(el('generate'),null);
  assert.equal(el('profile-username').value,'alice');
  el('profile-username').value='alicia';
  el('profile-name').value='Alicia';
  el('profile-form').querySelector('button').click();
  await tick();
  assert.equal(el('status').textContent,'@alicia');
  assert.equal(doc.querySelector('.outgoing time').textContent,new window.Date(1700000000000).toLocaleTimeString(undefined,{hour:'numeric',minute:'2-digit'}));
});

test('Hindi chat and list translate informal greetings without browser models', async t=>{
  const {window}=new JSDOM(fs.readFileSync('dist/index.html','utf8'),{
    url:'https://translingo.pythonanywhere.com/',runScripts:'outside-only'
  });
  t.after(()=>window.close());
  const peer={id:'@a',username:'@a',name:'A',lang:'en'};
  const texts=['Hiiii!!','Hey','hi, how r u?', 'high','hii'];
  const messages=texts.map((text,id)=>({id:id+1,from:peer.id,text,ts:Date.now(),lang:id===0?'hi':'en'}));
  const data={version:1,me:{id:'@me',username:'@me',name:'Me',lang:'hi',auto:1,original:0},
    contacts:[peer],requests:[],pending:[],conversations:{'@a':messages}};
  window.fetch=async()=>({ok:true,status:200,json:async()=>structuredClone(data)});
  const {detect,refresh}=window.eval(appSource+'\n;({detect,refresh})');
  await new Promise(resolve=>setImmediate(resolve));
  const doc=window.document;
  const bubbles=()=>[...doc.querySelectorAll('.incoming .bubble')].map(el=>el.firstChild.textContent);
  assert.deepEqual(bubbles(),['नमस्ते!','नमस्ते!','नमस्ते! आप कैसे हैं?','अनुवाद उपलब्ध नहीं है','नमस्ते!']);
  assert.equal(doc.querySelector('.contact-preview').textContent,'नमस्ते!');
  assert.equal(doc.getElementById('original-5'),null);
  assert.equal(detect('Hii!!','hi'),'en');
  data.me.auto=0;
  data.version++;
  await refresh();
  assert.equal(bubbles().at(-1),'नमस्ते!');
  assert.equal(doc.querySelector('.contact-preview').textContent,'नमस्ते!');
  let created=0;
  window.Translator={
    availability:async()=> 'available',
    create:async options=>{
      created++;
      assert.equal(options.sourceLanguage,'en');
      assert.equal(options.targetLanguage,'hi');
      return {translate:async text=>text==='See you at noon'?'दोपहर में मिलते हैं':'ऊँचा'};
    }
  };
  data.me.auto=1;
  data.version++;
  messages.push({...messages.at(-1),id:6,text:'See you at noon'});
  await refresh();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(created,1);
  assert.equal(bubbles().at(-1),'दोपहर में मिलते हैं');
  assert.equal(doc.querySelector('.contact-preview').textContent,'दोपहर में मिलते हैं');
});

test('each account sees only its chosen language in bubbles and previews',async t=>{
  const {window}=new JSDOM(fs.readFileSync('dist/index.html','utf8'),{
    url:'https://translingo.pythonanywhere.com/',runScripts:'outside-only'
  });
  t.after(()=>window.close());
  const me={id:'@me',username:'@me',name:'Me',lang:'hi',auto:1,original:0};
  const peer={id:'@s',username:'@s',name:'S',lang:'hi'};
  const messages=['hii','नमस्ते!','See you at noon','<unknown>','kaise ho'].map((text,i)=>({
    id:i+1,text,ts:Date.now(),from:me.id,lang:'hi',receipt:2
  }));
  const data={version:1,me,contacts:[peer],requests:[],pending:[],conversations:{'@s':messages}};
  window.fetch=async()=>({ok:true,status:200,json:async()=>structuredClone(data)});
  window.Translator={availability:async()=> 'available',create:async()=>({
    translate:async text=>text==='See you at noon'?'दोपहर में मिलते हैं':text
  })};
  const refresh=window.eval(appSource+'\n;refresh');
  const tick=()=>new Promise(resolve=>setImmediate(resolve));
  await tick();
  const doc=window.document;
  const sent=()=>doc.querySelectorAll('.outgoing .bubble');
  assert.deepEqual([...sent()].map(b=>b.textContent),['नमस्ते!','नमस्ते!','दोपहर में मिलते हैं','अनुवाद उपलब्ध नहीं है','आप कैसे हैं?']);
  assert.equal(doc.querySelector('.receipt').title,'Seen');
  assert.equal(doc.querySelector('.contact-preview').textContent,'आप कैसे हैं?');
  assert.equal(doc.querySelector('.outgoing [data-original]'),null);
  const example={id:6,from:me.id,lang:'hi',ts:Date.now(),text:'kya kr rhi ho'};
  messages.push(example);
  me.original=1;
  me.auto=0;
  async function check(lang,expected){
    me.lang=lang;
    data.version++;
    await refresh();await tick();
    assert.equal([...sent()].at(-1).textContent,expected);
    assert.equal(doc.querySelector('.contact-preview').textContent,expected);
    assert.equal(doc.querySelector('.sent-translation,.original,[data-original]'),null);
  }
  await check('hi','तुम क्या कर रही हो?');
  await check('es','¿Qué estás haciendo?');
  await check('de','Was machst du?');
  await check('fr','Que fais-tu ?');
  await check('hi-Latn','kya kr rhi ho');
  data.me={...peer,lang:'en',auto:0,original:1};
  data.contacts=[me];
  data.conversations={[me.id]:[example]};
  data.version++;
  await refresh();await tick();
  assert.equal(doc.querySelector('.incoming .bubble').textContent,'What are you doing?');
  assert.equal(doc.querySelector('.contact-preview').textContent,'What are you doing?');
  assert.equal(example.text,'kya kr rhi ho');
});

test('online mode detects arbitrary text only after mutual consent, and stops after withdrawal',async t=>{
  const {window}=new JSDOM(fs.readFileSync('dist/index.html','utf8'),{
    url:'https://translingo.pythonanywhere.com/',runScripts:'outside-only'
  });
  t.after(()=>window.close());
  const me={id:'@me',username:'@me',name:'Me',lang:'es'};
  const peer={id:'@s',username:'@s',name:'S',lang:'es',translationConsent:null,onlineTranslation:false};
  const text='kal library mein meri blue bottle le aana';
  const list=[{id:1,from:peer.id,text,lang:'es',ts:Date.now()}];
  const state={version:1,me,contacts:[peer],requests:[],pending:[],conversations:{'@s':list}};
  const calls=[];
  const reply=data=>({ok:true,status:200,json:async()=>structuredClone(data)});
  window.fetch=async(url,options)=>{
    if(url==='/api/state')return reply(state);
    if(url==='/api/translation-consent'){
      peer.translationConsent=Number(JSON.parse(options.body).allow);
      peer.onlineTranslation=false;
      state.version++;
      return reply({});
    }
    calls.push({url,options});
    return reply([[['Trae mi botella azul mañana.',text]],null,'hi']);
  };
  const doc=window.document,el=id=>doc.getElementById(id);
  el('modal').showModal=function(){this.open=true};
  el('modal').close=function(){this.open=false};
  const tick=()=>new Promise(resolve=>setImmediate(resolve));
  const refresh=window.eval(appSource+'\n;refresh');
  await tick();
  el('translate-prompt').click();
  el('allow-translation').click();
  await tick();
  assert.equal(calls.length,0);
  peer.onlineTranslation=true;
  state.version++;
  await refresh();await tick();
  assert.equal(calls.length,1);
  assert.match(calls[0].url,/sl=auto&tl=es/);
  assert.equal(calls[0].options.credentials,'omit');
  assert.deepEqual([...calls[0].options.body.keys()],['q']);
  assert.equal(calls[0].options.body.get('q'),text);
  assert.equal(doc.querySelector('.bubble').textContent,'Trae mi botella azul mañana.');
  assert.equal(doc.querySelector('.contact-preview').textContent,'Trae mi botella azul mañana.');
  el('online-translation').click();
  el('local-only').click();
  await tick();
  list.push({...list[0],id:2,text:'this stays on device'});
  state.version++;
  await refresh();await tick();
  assert.equal(calls.length,1);
});

test('language search, consent prompt, and automatic translation across new language pairs',async t=>{
  const {window}=new JSDOM(fs.readFileSync('dist/index.html','utf8'),{
    url:'https://translingo.pythonanywhere.com/',runScripts:'outside-only'
  });
  t.after(()=>window.close());
  const me={id:'@me',username:'@me',name:'Me',lang:'en'};
  const peer={id:'@s',username:'@s',name:'S',lang:'ja',translationConsent:null,onlineTranslation:false};
  const list=[{id:1,from:me.id,text:'Please save a seat near the window',lang:'ja',ts:Date.now()}];
  const state={version:1,me,contacts:[peer],requests:[],pending:[],conversations:{'@s':list}};
  const calls=[];
  const reply=data=>({ok:true,status:200,json:async()=>structuredClone(data)});
  window.fetch=async(url,options)=>{
    if(url==='/api/state')return reply(state);
    if(url==='/api/profile'){
      me.lang=JSON.parse(options.body).lang;
      state.version++;
      return reply({});
    }
    if(url==='/api/translation-consent'){
      peer.translationConsent=1;
      peer.onlineTranslation=true;
      state.version++;
      return reply({});
    }
    calls.push(url);
    if(calls.length===1)return {ok:false,status:503};
    if(url.endsWith('tl=ja'))return reply([[['窓側の席を取っておいてください。']],null,'en']);
    return reply([[['खिड़की के पास सीट रखना।'],[null,null,'khidki ke paas seat rakhna.']],null,'en']);
  };
  const doc=window.document,el=id=>doc.getElementById(id);
  el('modal').showModal=function(){this.open=true};
  el('modal').close=function(){this.open=false};
  const tick=()=>new Promise(resolve=>setImmediate(resolve));
  window.eval(appSource);
  await tick();
  assert.equal(el('my-language').options.length,250);
  el('language-search').value='Japanese';
  el('language-search').oninput();
  assert.equal(el('my-language').options.length,2);
  el('my-language').value='ja';
  el('my-language').dispatchEvent(new window.Event('change'));
  await tick();
  assert.equal(calls.length,0);
  assert.equal(el('modal').open,true);
  el('allow-translation').click();
  await tick();
  assert.match(calls[0],/sl=auto&tl=ja/);
  doc.querySelector('.translation-action').click();
  await tick();
  assert.equal(doc.querySelector('.bubble').textContent,'窓側の席を取っておいてください。');
  el('my-language').value='hi-Latn';
  el('my-language').dispatchEvent(new window.Event('change'));
  await tick();
  assert.equal(doc.querySelector('.bubble').textContent,'khidki ke paas seat rakhna.');
  assert.equal(doc.querySelector('.contact-preview').textContent,'khidki ke paas seat rakhna.');
});

test('online translation cancels outstanding and queued work when permission is withdrawn',async t=>{
  const {window}=new JSDOM('',{runScripts:'outside-only'});
  t.after(()=>window.close());
  const translator=window.eval(fs.readFileSync('dist/translate.js','utf8')+'\n;createOnlineTranslator()');
  const calls=[];
  window.fetch=(_,options)=>new Promise((resolve,reject)=>{
    calls.push(options.signal);
    options.signal.addEventListener('abort',()=>reject(new Error('aborted')));
  });
  translator.sync({me:{id:'one',lang:'hi'},contacts:[{id:'two',translationConsent:1,onlineTranslation:true}]});
  const jobs=Array.from({length:6},(_,i)=>translator.lookup('two','sample '+i,'hi'));
  translator.sync(null);
  assert.deepEqual(await Promise.all(jobs),Array(6).fill(null));
  assert.equal(calls.length,3);
  assert.ok(calls.every(s=>s.aborted));
});

test('post, view and delete a text story',async t=>{
  const {window}=new JSDOM(fs.readFileSync('dist/index.html','utf8'),{
    url:'http://127.0.0.1:8000/',runScripts:'outside-only'
  });
  t.after(()=>window.close());
  const el=id=>window.document.getElementById(id);
  const tick=()=>new Promise(resolve=>setImmediate(resolve));
  el('modal').showModal=function(){this.open=true};
  el('modal').close=function(){this.open=false};
  window.confirm=()=>true;
  let items=[];
  window.fetch=async(url,options)=>{
    const data=JSON.parse(options.body);
    let result={};
    if(url==='/api/state')result={version:1,me:{id:'@me',username:'@me',name:'Me',lang:'en'},contacts:[],requests:[],pending:[],conversations:{}};
    if(url==='/api/story-list')result={items:structuredClone(items)};
    if(url==='/api/story-post')items=[{owner:'@me',id:1,created:Date.now(),name:'Me',body:data.text,theme:data.theme}];
    if(url==='/api/story-open')result={...items[0],viewers:[]};
    if(url==='/api/story-delete')items=[];
    return {ok:true,status:200,json:async()=>result};
  };
  window.eval(appSource+'\n'+fs.readFileSync('dist/stories.js','utf8'));
  await tick();
  assert.equal(el('nav-chat').nextElementSibling,el('stories'));
  el('mobile-stories').click();
  assert.ok(el('add-story'));
  el('modal').close();
  el('stories').click();
  el('add-story').click();
  assert.ok(el('story-text'));
  el('modal').close();
  el('quick-story').click();
  el('story-text').value='Hello <friends>';
  el('themes').children[2].click();
  el('share-story').click();
  await tick();
  assert.ok(window.document.querySelector('.story-row'));
  assert.equal(el('story-shortcuts').querySelector('small').textContent,'My story');
  el('modal').close();
  el('story-shortcuts').firstChild.click();
  await tick();
  assert.equal(el('slide').textContent,'Hello <friends>');
  assert.equal(el('slide').dataset.theme,'2');
  el('remove-story').click();
  await tick();
  assert.equal(items.length,0);
  assert.ok(window.document.querySelector('.story-empty'));
  assert.equal(el('story-shortcuts').childElementCount,0);
  el('modal').close();
  items=[{owner:'@sam',id:2,name:'Sam',body:'Hi',theme:1,created:Date.now()}];
  window.dispatchEvent(new window.Event('chat-state'));
  await tick();
  el('story-shortcuts').querySelector('.fresh').click();
  await tick();
  assert.equal(el('slide').textContent,'Hi');
  assert.equal(el('story-shortcuts').querySelector('.fresh'),null);
  assert.equal(el('remove-story'),null);
});

test('reset link shows only new password fields and submits token', async t=>{
  const token='a'.repeat(43);
  const {window}=new JSDOM(fs.readFileSync('dist/index.html','utf8'),{
    url:'http://127.0.0.1:8000/#reset='+token,runScripts:'outside-only'
  });
  t.after(()=>window.close());
  const el=id=>window.document.getElementById(id);
  let request;
  window.fetch=async(url,opts)=>{
    if(url==='/api/reset')request=JSON.parse(opts.body);
    return {ok:true,status:200,json:async()=>({})};
  };
  el('modal').showModal=()=>{};
  window.eval(appSource);
  assert.equal(window.location.hash,'');
  assert.equal(el('username-field').hidden,true);
  assert.equal(el('reset-fields'),null);
  el('auth').elements.password.value='new-password';
  el('auth').elements.repeat.value='new-password';
  el('submit').click();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(request.token,token);
  assert.equal(el('submit').textContent,'Sign in');
});
