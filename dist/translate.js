'use strict';
// This unofficial Google endpoint can throttle requests or change its response.
// Keep the application usable without a connection or consent.
function createOnlineTranslator(onDevice){
 const scripts={hi:/[\u0900-\u097f]/,mr:/[\u0900-\u097f]/,gu:/[\u0a80-\u0aff]/,
   ta:/[\u0b80-\u0bff]/,te:/[\u0c00-\u0c7f]/,pa:/[\u0a00-\u0a7f]/,bn:/[\u0980-\u09ff]/};
 const chats=new Map(), queue=[];
 let running=0, cooldown=0;
 function sync(state){
   const allowed=new Set();
   for(const c of state?.contacts||[]){
     const both=c.onlineTranslation===true;
     if(c.translationConsent!==1||(!both&&c.translateOwn!==true))continue;
     allowed.add(c.id);
     const ids=new Map((state.conversations?.[c.id]||[]).filter(m=>both||m.from===state.me.id).map(m=>[m.text,m.id]));
     const current=chats.get(c.id);
     if(current)current.ids=ids;
     if(current?.owner===state.me.id&&current.target===state.me.lang&&current.both===both)continue;
     revoke(c.id);
     chats.set(c.id,{both,owner:state.me.id,target:state.me.lang,ids,backend:state.serverTranslation,controller:new AbortController(),memo:new Map()});
   }
   for(const id of chats.keys())if(!allowed.has(id))revoke(id);
 }
 function revoke(id){
   chats.get(id)?.controller.abort();
   chats.delete(id);
 }
 async function request(text,source,target,signal){
   if(signal.aborted||Date.now()<cooldown)throw new Error('Paused');
   const controller=new AbortController();
   const stop=()=>controller.abort();
   signal.addEventListener('abort',stop,{once:true});
   const timer=setTimeout(stop,10000);
   try{
     const url='https://translate.googleapis.com/translate_a/single?client=gtx&dt=t&dt=rm&sl='+source+'&tl='+target;
     const response=await fetch(url,{
       method:'POST',body:new URLSearchParams({q:text}),credentials:'omit',
       redirect:'error',referrerPolicy:'no-referrer',cache:'no-store',signal:controller.signal
     });
     if(response.status===429)cooldown=Date.now()+60000;
     if(!response.ok)throw new Error('Service unavailable');
     const [parts,,detected]=await response.json();
     const result=parts.map(part=>part[0]||'').join('').trim();
     const roman=parts.map(part=>part[2]||'').join('').trim();
     if(!result)throw new Error('No translation');
     return {result,roman,detected};
   }finally{
     clearTimeout(timer);
     signal.removeEventListener('abort',stop);
   }
 }
 async function translate(text,chat){
   const {target,controller:{signal}}=chat;
   let source='auto';
   const message=chat.ids.get(text);
   if(chat.backend&&message){
     try{
       const response=await fetch('/api/translate',{
         method:'POST',headers:{'Content-Type':'application/json'},
         body:JSON.stringify({account:chat.owner,message}),signal
       });
       if(!response.ok)return null;
       const {result,cloud,target:language,prepared}=await response.json();
       if(language&&language!==target)return null;
       // Do not send Cloud messages to a second endpoint on errors or unchanged text.
       if(cloud)return result||null;
       if(result&&result.trim()!==text.trim())return result;
       if(prepared){
         text=prepared;
         source='hi';
         // Local browser models need Devanagari input, not the sender's profile language.
         if(onDevice&&target!=='hi'&&target!=='hi-Latn'&&!signal.aborted){
           try{
             const local=await onDevice(text,source,target);
             if(local?.trim()&&local.trim()!==text.trim()&&(!scripts[target]||scripts[target].test(local)))return local;
           }catch{ /* Keep the approved online fallback available. */ }
         }
       }
     }catch{return null}
   }
   const lang=target==='hi-Latn'?'hi':target;
   if(source==='hi'&&lang==='hi'&&/[a-z]/i.test(text)){
     const english=await request(text,'hi','en',signal);
     if(english.result===text)return null;
     text=english.result;
     source='en';
   }
   let output=await request(text,source,lang,signal);
   if(source==='hi'&&lang!=='hi'&&output.result===text)return null;
   if(target==='hi-Latn')return output.roman||(!/[\u0900-\u097f]/.test(output.result)?output.result:null);
   // Google can echo romanized Hindi unchanged for Hindi -> Hindi.
   if(lang==='hi'&&output.detected==='hi'&&!/[\u0900-\u097f]/.test(output.result)&&/[a-z]/i.test(output.result)){
     const english=await request(text,'hi','en',signal);
     output=await request(english.result,'en','hi',signal);
   }
   if(scripts[target]&&/\p{L}/u.test(output.result)&&!scripts[target].test(output.result))return null;
   return output.result;
 }
 function drain(){
   while(running<3&&queue.length){
     const {chat,text,done}=queue.shift();
     if(chat.controller.signal.aborted){done(null);continue}
     running++;
     translate(text,chat).then(value=>done(chat.controller.signal.aborted?null:value),()=>done(null))
       .finally(()=>{running--;drain()});
   }
 }
 function lookup(id,text,target){
   const chat=chats.get(id);
   if(!chat||target!==chat.target||(!chat.both&&!chat.ids.has(text)))return null;
   const saved=chat.memo.get(text);
   if(saved&&saved.until>Date.now())return saved.promise;
   const item={until:Infinity};
   item.promise=new Promise(done=>{queue.push({chat,text,done});drain()}).then(value=>{
     if(!value)item.until=Date.now()+30000;
     else item.value=value;
     return value;
   });
   chat.memo.set(text,item);
   return item.promise;
 }
 function peek(id,text,target){
   const chat=chats.get(id);
   return chat?.target===target?chat.memo.get(text)?.value:null;
 }
 function retry(id,text){
   const memo=chats.get(id)?.memo;
   if(memo?.get(text)?.until<Infinity)memo.delete(text);
 }
 return {sync,revoke,lookup,peek,retry};
}
