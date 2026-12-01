'use strict';
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="clearbridge-token"]').content;
let active=null, revision=0, recording=null, recordTimer=null, polling=null, feedbackAudio=null;
const terminal=new Set(['practice-approved','executed','cancelled','expired','rejected','failed','target-changed']);
async function api(path,data){
  const controller=new AbortController(), timeout=setTimeout(()=>controller.abort(),35000);
  try{
    const response=await fetch('/api/'+path,{method:data===undefined?'GET':'POST',headers:{'Content-Type':'application/json','X-ClearBridge-Token':token},body:data===undefined?undefined:JSON.stringify(data),signal:controller.signal});
    const value=await response.json(); if(!response.ok)throw new Error(value.error||'Please retry.'); return value;
  }catch(e){if(e.name==='AbortError')throw new Error('The service timed out. Cancel and try again.');throw e;}
  finally{clearTimeout(timeout);}
}
function status(text){$('status').textContent=text;}
async function feedback(event){
  if(!$('voice').checked)return;
  try{
    const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),31000);
    let response;
    try{response=await fetch('/api/feedback',{method:'POST',headers:{'Content-Type':'application/json','X-ClearBridge-Token':token},body:JSON.stringify({event}),signal:controller.signal});}finally{clearTimeout(timer);}
    if(!response.ok)return;
    const url=URL.createObjectURL(await response.blob());
    if(feedbackAudio)feedbackAudio.pause();
    feedbackAudio=new Audio(url);feedbackAudio.volume=Number($('volume').value);
    feedbackAudio.onended=()=>URL.revokeObjectURL(url);
    await feedbackAudio.play().catch(()=>URL.revokeObjectURL(url));
  }catch{/* Visual feedback always remains available. */}
}
function stopRecording(){if(recording){recording.abort();recording=null;}clearTimeout(recordTimer);$('listen').textContent='Start microphone';}
async function invalidate(message='Request changed. Review it again before approving.'){
  revision++; const id=active;active=null;clearTimeout(polling);$('approve').disabled=true;$('cancel').disabled=true;$('review').disabled=false;
  $('proposal').textContent='Your proposed action will appear here.';$('expiry').textContent='';
  if(id){status(message);try{await api('cancel',{id});await refresh();}catch(e){status('Approval disabled. '+e.message);}}
}
async function refresh(){
  const state=await api('state');
  $('mode').textContent=state.demo?'Offline example mode':(state.practice?'Practice mode is on':'Live practice window mode');
  $('history').replaceChildren();
  for(const row of state.history){const li=document.createElement('li'),time=document.createElement('time');li.textContent=`${row.kind.replaceAll('_',' ')} · ${row.outcome.replaceAll('-',' ')}`;time.textContent=row.created_at+' UTC';li.append(time);$('history').append(li);}
  if(!state.history.length){const li=document.createElement('li');li.textContent='No activity yet.';$('history').append(li);}
  return state;
}
async function poll(id){
  if(active!==id)return;
  try{
    const state=await api('request?id='+encodeURIComponent(id));if(active!==id)return;
    if(terminal.has(state.status)){
      const messages={'practice-approved':'Practice complete. No computer input was sent.',executed:'Approved action completed.',cancelled:'Request cancelled. Any input already sent cannot be undone.',expired:'Approval expired. Review the request again.',rejected:'Request rejected. Try one supported task.',failed:'Action stopped. Check that the practice window is focused, unchanged and unobstructed. Then review again.','target-changed':'Target changed. Review again.'};
      status(messages[state.status]);$('approve').disabled=true;$('cancel').disabled=true;$('review').disabled=false;$('expiry').textContent='';$('proposal').textContent=messages[state.status];active=null;
      feedback(state.status==='practice-approved'?'practice':state.status==='executed'?'executed':state.status==='cancelled'?'cancelled':'failed');await refresh();return;
    }
    if(state.status==='pending')$('expiry').textContent=`Approval expires in ${state.expires_in} seconds.`;
    if(state.status==='executing')status('Performing the approved action. Keep the practice window focused.');
    polling=setTimeout(()=>poll(id),500);
  }catch(e){if(active===id){$('approve').disabled=true;status(e.message);}}
}
$('request').addEventListener('input',()=>invalidate());
document.querySelectorAll('[data-example]').forEach(button=>button.addEventListener('click',()=>{$('request').value=button.dataset.example;invalidate();$('request').focus();}));
$('review').addEventListener('click',async()=>{
  const text=$('request').value.trim();if(!text){status('Please speak or type a request first.');$('request').focus();return;}
  stopRecording();await invalidate();const myRevision=revision;const id=crypto.randomUUID();active=id;
  $('review').disabled=true;$('cancel').disabled=false;status('Processing your request. This may take up to 30 seconds.');
  try{
    const result=await api('submit',{id,text});if(active!==id||myRevision!==revision)return;
    $('proposal').textContent=result.description;$('approve').disabled=false;$('review').disabled=false;status('Ready for your review. Approve only if the action matches your request.');feedback('ready');poll(id);
  }catch(e){if(active===id){status(e.message);$('review').disabled=false;$('cancel').disabled=false;$('approve').disabled=true;await refresh().catch(()=>{});}}
});
$('approve').addEventListener('click',async()=>{
  const id=active;if(!id)return;$('approve').disabled=true;$('review').disabled=true;
  try{const result=await api('approve',{id,text:$('request').value});if(active!==id)return;
    if(result.status==='queued')status('Approved. Within 5 seconds, switch to the practice window and click its text box.');
    clearTimeout(polling);poll(id);
  }catch(e){status(e.message);$('review').disabled=false;}
});
$('cancel').addEventListener('click',async()=>{stopRecording();await invalidate('Request cancelled. Already-sent input cannot be undone.');status('Request cancelled. Already-sent input cannot be undone.');feedback('cancelled');});
$('save-settings').addEventListener('click',async()=>{
  stopRecording();await invalidate('Settings changed. Review your request again.');
  try{await api('settings',{practice:$('practice').checked,voice:$('voice').checked,volume:Number($('volume').value)});await refresh();status('Settings saved.');}
  catch(e){status(e.message);const state=await refresh();$('practice').checked=state.practice;}
});
['practice','voice','volume'].forEach(id=>$(id).addEventListener('change',()=>invalidate('Save your settings, then review again.')));
$('target').addEventListener('click',async()=>{try{status((await api('target',{})).message);}catch(e){status(e.message);}});
$('listen').addEventListener('click',async()=>{
  if(recording){stopRecording();status('Recording stopped. Review any transcript before submitting.');return;}
  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!Recognition){status('Speech recognition is unavailable in this browser. Try Microsoft Edge or Chrome, or type your request.');return;}
  await invalidate();const mine=revision;const speech=new Recognition();recording=speech;speech.lang='en-US';speech.interimResults=false;speech.continuous=false;
  $('listen').textContent='Stop microphone';status('Starting microphone. Allow access if your browser asks.');$('cancel').disabled=false;
  speech.onstart=()=>status('Listening. Say one request. Recording stops within 30 seconds.');
  speech.onresult=e=>{if(mine!==revision)return;$('request').value=e.results[0][0].transcript;status('Speech converted to text. Edit it if needed, then choose Review request.');feedback('transcribed');};
  speech.onerror=e=>{if(mine!==revision)return;status(e.error==='not-allowed'?'Microphone access was denied. Allow it in browser and Windows microphone settings, or type your request.':'Speech recognition could not finish. Check your connection or type your request.');};
  speech.onend=()=>{if(recording===speech)recording=null;clearTimeout(recordTimer);$('listen').textContent='Start microphone';if(!active)$('cancel').disabled=true;};
  try{speech.start();recordTimer=setTimeout(()=>{stopRecording();status('Recording timed out. Try again or type your request.');},30000);}catch{stopRecording();status('Microphone could not start. You can type instead.');}
});
window.addEventListener('pagehide',()=>{if(active)fetch('/api/cancel',{method:'POST',headers:{'Content-Type':'application/json','X-ClearBridge-Token':token},body:JSON.stringify({id:active}),keepalive:true}).catch(()=>{});});
(async()=>{try{const state=await refresh();$('practice').checked=state.practice;$('voice').checked=state.voice;$('volume').value=state.volume;status(state.configured?'Ready. Try an example or enter your own request.':'An API key is not configured. See the run guide, or restart with --demo for offline examples.');}catch(e){status(e.message);}})();
