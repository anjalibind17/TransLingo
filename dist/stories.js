'use strict';
(()=>{
 const entries=[$('stories'),$('mobile-stories')];
 const themes=['Ocean','Plum','Sunset','Forest','Midnight'];
 let items=[], sequence=0, feedRequest=0, expiry;
 const mine=item=>item.owner===viewerId();
 const stamp=created=>new Date(created).toLocaleTimeString(undefined,{hour:'numeric',minute:'2-digit'});
 const day=86400000;

 function screen(title,html){
   clearTimeout(expiry);
   sequence++;
   showModal(title,'<section id="story-panel">'+html+'</section>');
 }
 function badge(){
   renderShortcuts();
   const unseen=items.filter(s=>!mine(s)&&!s.viewed).length;
   for(const entry of entries){
     entry.classList.toggle('unseen',unseen>0);
     entry.title=unseen?unseen+' unseen stories':'Stories';
     entry.setAttribute('aria-label',entry.title);
   }
 }
 async function loadFeed(){
   if(!state)return;
   const request=++feedRequest;
   const feed=await api('story-list');
   if(request!==feedRequest)return;
   items=feed.items;
   badge();
   if(!modal.open)return;
   if($('story-list'))renderList();
   const current=$('story-view');
   if(current&&!items.some(s=>s.id===Number(current.dataset.id)))openList();
 }
 function sync(){
   loadFeed().catch(()=>{if($('story-list'))$('modal-error').textContent='Could not load stories.'});
 }
 window.addEventListener('chat-state',sync);
 setInterval(()=>{if(!document.hidden)sync()},12000);
 if(state)sync();
 for(const entry of entries)entry.onclick=openList;
 $('quick-story').onclick=compose;

 function openList(){
   screen('Stories',`
     <button id="add-story"><span>+</span>Add story</button>
     <div id="my-stories"></div>
     <h3 id="story-friends-title">Friends’ stories</h3>
     <div class="friend-search" id="story-search-box" hidden>${svg('search')}
       <input type="search" id="story-search" aria-label="Search friends’ stories" placeholder="Search by name or @username" autocomplete="off">
     </div>
     <div id="story-list" aria-labelledby="story-friends-title"></div>`);
   $('add-story').onclick=compose;
   $('story-search').oninput=renderList;
   renderList();
   sync();
 }
 function storyGroups(){
   const groups=new Map();
   for(const story of items){
     if(!groups.has(story.owner))groups.set(story.owner,[]);
     groups.get(story.owner).push(story);
   }
   return [...groups.values()].map(group=>{
     const newest=group[0],own=mine(newest);
     const next=[...group].reverse().find(s=>!s.viewed);
     return {newest,own,count:group.length,fresh:!own&&!!next,
       label:own?'My story':newest.name,target:own?newest:next||group.at(-1)};
   }).sort((a,b)=>Number(b.own)-Number(a.own)||Number(b.fresh)-Number(a.fresh));
 }
 let lastFeed;
 function renderShortcuts(){
   const strip=$('story-shortcuts');
   const groups=storyGroups();
   const key=JSON.stringify(groups);
   if(key===lastFeed)return;
   lastFeed=key;
   strip.replaceChildren(...groups.map(({label,newest,fresh,target,count})=>{
     const button=document.createElement('button');
     button.classList.toggle('fresh',fresh);
     button.title=label+' · '+count+(count===1?' story':' stories')+(fresh?', unseen':'');
     button.setAttribute('aria-label',button.title);
     button.innerHTML='<span class="story-ring">'+esc(initials(newest.name))+'</span><small dir="auto">'+esc(label)+'</small>';
     button.onclick=()=>view(target);
     return button;
   }));
 }
 function storyRow({newest,label,fresh,target,count,own},username){
   const row=document.createElement('button');
   row.className='friend-row story-row'+(fresh?' fresh':'');
   row.innerHTML='<span class="avatar story-ring" aria-hidden="true">'+esc(initials(newest.name))+'</span>'+
     '<span class="friend-info"><strong dir="auto">'+esc(label)+'</strong><span>'+esc(username)+'</span></span>'+
     '<span class="story-summary"><span>'+(fresh?'New · ':'')+count+(count===1?' story':' stories')+
     '</span><small>'+esc(stamp(newest.created))+'</small></span><b aria-hidden="true">›</b>';
   row.onclick=()=>view(target);
   return row;
 }
 function renderList(){
   const list=$('story-list'),groups=storyGroups();
   const own=groups.find(g=>g.own),friends=groups.filter(g=>!g.own);
   $('my-stories').replaceChildren(...(own?[storyRow(own,viewer().username)]:[]));
   $('story-friends-title').textContent='Friends’ stories ('+friends.length+')';
   const query=$('story-search').value.trim().toLowerCase();
   $('story-search-box').hidden=!friends.length&&!query;
   const names=new Map(state.contacts.map(c=>[c.id,c.username]));
   const rows=[];
   for(const group of friends){
     const username=names.get(group.newest.owner)||'';
     if(query&&![group.label,username].some(value=>value.toLowerCase().includes(query)))continue;
     rows.push(storyRow(group,username));
   }
   list.replaceChildren(...rows);
   if(!rows.length)list.innerHTML='<p class="story-empty">'+(friends.length?'No matching friends.':'No stories from friends yet.')+'</p>';
 }

 async function encodePhoto(file){
   if(!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>12*1024*1024)
     throw new Error('Choose a JPG, PNG or WebP up to 12 MB.');
   const bitmap=await createImageBitmap(file);
   try{
     const canvas=document.createElement('canvas');
     const scale=Math.min(1,1440/Math.max(bitmap.width,bitmap.height));
     canvas.width=Math.max(1,Math.round(bitmap.width*scale));
     canvas.height=Math.max(1,Math.round(bitmap.height*scale));
     const ctx=canvas.getContext('2d');
     ctx.fillStyle='#132b40';
     ctx.fillRect(0,0,canvas.width,canvas.height);
     ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
     for(const quality of [.86,.7,.5,.32]){
       const photo=canvas.toDataURL('image/jpeg',quality).split(',')[1];
       if(photo.length<=865000)return photo;
     }
     throw new Error('Choose a smaller photo.');
   }finally{bitmap.close()}
 }

 function compose(){
   screen('New story',`
     <div class="story-card" id="draft" data-theme="0">
       <img alt="Story preview" hidden>
       <textarea id="story-text" aria-label="Story text" maxlength="280" placeholder="What’s on your mind?" dir="auto"></textarea>
     </div>
     <div class="story-tools">
       <button id="story-photo">Add photo</button>
       <input id="story-file" type="file" accept="image/jpeg,image/png,image/webp" hidden>
       <div id="themes">${themes.map((name,i)=>'<button data-theme="'+i+'" aria-label="'+name+'" aria-pressed="'+(i===0)+'"></button>').join('')}</div>
     </div>
     <small class="story-privacy">Visible to accepted contacts for 24 hours.</small>
     <div class="story-actions"><button id="story-back">Back</button><button class="story-primary" id="share-story">Share story</button></div>`);
   const draft=$('draft'),text=$('story-text'),photoBtn=$('story-photo'),file=$('story-file');
   const submit=$('share-story'),error=$('modal-error'),img=draft.querySelector('img');
   let photo='';
   for(const choice of $('themes').children)choice.onclick=()=>{
     draft.dataset.theme=choice.dataset.theme;
     for(const c of $('themes').children)c.setAttribute('aria-pressed',String(c===choice));
   };
   photoBtn.onclick=()=>{
     if(!photo)return file.click();
     photo='';img.hidden=true;img.removeAttribute('src');file.value='';
     draft.classList.remove('has-photo');photoBtn.textContent='Add photo';text.placeholder='What’s on your mind?';
   };
   file.onchange=async()=>{
     if(!file.files.length)return;
     photoBtn.disabled=submit.disabled=true;
     error.textContent='';
     try{
       photo=await encodePhoto(file.files[0]);
       img.src='data:image/jpeg;base64,'+photo;
       img.hidden=false;draft.classList.add('has-photo');
       photoBtn.textContent='Remove photo';text.placeholder='Add a caption';
     }catch(e){error.textContent=e.message;file.value=''}
     finally{photoBtn.disabled=submit.disabled=false}
   };
   $('story-back').onclick=openList;
   submit.onclick=async()=>{
     if(!photo&&!text.value.trim()){error.textContent='Write something or add a photo.';return}
     submit.disabled=true;
     try{
       await api('story-post',{text:text.value.trim(),photo,theme:Number(draft.dataset.theme)});
       if(modal.open&&submit.isConnected)openList();
       else sync();
       toast('Story shared');
     }catch(e){error.textContent=e.message;submit.disabled=false}
   };
   text.focus();
 }

 async function view(story){
   const own=mine(story);
   const group=items.filter(s=>s.owner===story.owner).reverse();
   const index=group.findIndex(s=>s.id===story.id);
   screen(own?'My story':story.name,`
     <div id="story-view" data-id="${story.id}">
       <div class="story-progress">${group.map((_,i)=>'<i class="'+(i<=index?'filled':'')+'"></i>').join('')}</div>
       <div class="story-card" id="slide" data-theme="4">Loading…</div>
       <div class="story-actions"><button id="story-back">Stories</button>
       <small>${esc(stamp(story.created))}</small>
       <button id="story-prev" aria-label="Previous story" ${index===0?'disabled':''}>‹</button>
       <button id="story-next" aria-label="Next story">›</button></div>
     </div>`);
   const current=sequence;
   $('story-back').onclick=openList;
   $('story-prev').onclick=()=>view(group[index-1]);
   $('story-next').onclick=()=>index+1<group.length?view(group[index+1]):openList();
   try{
     const item=await api('story-open',{id:story.id});
     if(sequence!==current||!modal.open||!$('slide'))return;
     const opened=items.find(s=>s.id===story.id);
     if(opened&&!own)opened.viewed=true;
     badge();
     const slide=$('slide');
     slide.dataset.theme=item.theme;
     slide.replaceChildren();
     if(item.photo){
       const img=new Image();
       img.alt='Story photo';
       img.src='data:image/jpeg;base64,'+item.photo;
       slide.append(img);slide.classList.add('has-photo');
     }
     if(item.body){
       const caption=document.createElement('p');
       caption.dir='auto';caption.textContent=item.body;slide.append(caption);
     }
     if(own){
       $('story-view').insertAdjacentHTML('beforeend','<div class="story-actions"><details><summary>Views · '+item.viewers.length+'</summary>'+
         item.viewers.map(v=>'<p>'+esc(v)+'</p>').join('')+'</details><button id="remove-story">Delete</button></div>');
       $('remove-story').onclick=async()=>{
         if(!window.confirm('Delete this story for all your contacts?'))return;
         try{
           await api('story-delete',{id:story.id});
           items=items.filter(s=>s.id!==story.id);
           badge();
           if(current===sequence&&modal.open)openList();
         }catch(e){if(current===sequence)$('modal-error').textContent=e.message}
       };
     }
     expiry=setTimeout(()=>{if(current===sequence&&modal.open&&$('story-view'))openList()},
       Math.max(0,story.created+day-Date.now()));
   }catch(e){
     if(current===sequence&&$('slide'))$('slide').textContent=e.message;
   }
 }
})();
