const fileTab=document.querySelector('#file-tab');
const linkTab=document.querySelector('#link-tab');
const filePanel=document.querySelector('#file-panel');
const linkPanel=document.querySelector('#link-panel');
const fileInput=document.querySelector('#video-file');
const dropzone=document.querySelector('#dropzone');
const statusBox=document.querySelector('#status');
const button=document.querySelector('#transcribe');
const linkInput=document.querySelector('#instagram-url');
let selectedFile=null;
let transcript='';
let maxUploadMB=200;

fetch('/api/config').then(response=>response.ok?response.json():null).then(config=>{
  if(!config)return;
  maxUploadMB=config.max_upload_mb||maxUploadMB;
  document.querySelector('.file-meta').textContent=`MP4, MOV, WEBM · UP TO ${maxUploadMB} MB`;
}).catch(()=>{});

function setSource(source){
  const isFile=source==='file';
  fileTab.classList.toggle('active',isFile);linkTab.classList.toggle('active',!isFile);
  fileTab.setAttribute('aria-selected',String(isFile));linkTab.setAttribute('aria-selected',String(!isFile));
  filePanel.hidden=!isFile;linkPanel.hidden=isFile;
  hideStatus();
}
fileTab.addEventListener('click',()=>setSource('file'));
linkTab.addEventListener('click',()=>setSource('link'));
linkInput.addEventListener('input',()=>document.querySelector('#clear-url').hidden=!linkInput.value);
document.querySelector('#clear-url').addEventListener('click',()=>{linkInput.value='';linkInput.focus();document.querySelector('#clear-url').hidden=true});
fileInput.addEventListener('change',()=>selectFile(fileInput.files?.[0]));
for(const eventName of ['dragenter','dragover'])dropzone.addEventListener(eventName,event=>{event.preventDefault();dropzone.classList.add('dragover')});
for(const eventName of ['dragleave','drop'])dropzone.addEventListener(eventName,event=>{event.preventDefault();dropzone.classList.remove('dragover')});
dropzone.addEventListener('drop',event=>selectFile(event.dataTransfer.files?.[0]));

function selectFile(file){
  if(!file)return;
  if(file.size>maxUploadMB*1024*1024){showStatus(`That file is over ${maxUploadMB} MB. Choose a smaller video or use an Instagram link.`,true);return}
  if(!file.type.startsWith('video/')&&!file.type.startsWith('audio/')){showStatus('Choose a video or audio file to transcribe.',true);return}
  selectedFile=file;document.querySelector('#drop-title').textContent=file.name;
  document.querySelector('#drop-subtitle').textContent=`${formatBytes(file.size)} · Ready to transcribe`;
  hideStatus();
}
function formatBytes(bytes){return bytes<1024*1024?`${Math.round(bytes/1024)} KB`:`${(bytes/1024/1024).toFixed(1)} MB`}
function showStatus(message,error=false){statusBox.hidden=false;statusBox.className=`status${error?' error':''}`;statusBox.textContent=message}
function loadingStatus(message){statusBox.hidden=false;statusBox.className='status loading';statusBox.innerHTML=`<span class="spinner" aria-hidden="true"></span><span>${message}</span>`}
function hideStatus(){statusBox.hidden=true;statusBox.textContent='';statusBox.className='status'}
function validInstagramUrl(value){try{const url=new URL(value);return ['instagram.com','www.instagram.com','m.instagram.com'].includes(url.hostname)&&/^\/(reel|reels|p|tv)\//.test(url.pathname)}catch{return false}}

button.addEventListener('click',async()=>{
  const isFile=linkPanel.hidden;
  const url=linkInput.value.trim();
  if(isFile&&!selectedFile){showStatus('Choose a video first, then I’ll turn it into text.',true);return}
  if(!isFile&&!validInstagramUrl(url)){showStatus('Paste a valid public Instagram Reel or post link to continue.',true);return}
  const body=new FormData();
  if(isFile)body.append('file',selectedFile);else body.append('url',url);
  const language=document.querySelector('#language').value;if(language!=='auto')body.append('language',language);
  button.disabled=true;button.querySelector('span:first-child').textContent='Transcribing…';
  loadingStatus(isFile?'Loading the local Whisper model if needed, then transcribing…':'Fetching the Instagram video, loading Whisper if needed, then transcribing locally… The first transcription downloads about 150 MB and may take a few minutes.');
  try{
    const response=await fetch('/api/transcribe',{method:'POST',body});
    const data=await response.json().catch(()=>({}));
    if(!response.ok)throw new Error(data.detail||'Transcription failed. Please try again.');
    transcript=data.text||'';document.querySelector('#transcript-text').textContent=transcript;
    const words=transcript.trim()?transcript.trim().split(/\s+/).length:0;
    document.querySelector('#word-count').textContent=`${words.toLocaleString()} WORD${words===1?'':'S'}`;
    document.querySelector('#result-source').textContent=isFile?'UPLOADED VIDEO':'INSTAGRAM VIDEO';
    document.querySelector('#result').hidden=false;hideStatus();document.querySelector('#result').scrollIntoView({behavior:'smooth',block:'start'});
  }catch(error){
    const message=error instanceof TypeError||error.message==='Failed to fetch'
      ?'Could not reach the local transcription server. Run start.bat in the transcribe-studio folder, then open http://127.0.0.1:8000 in your browser.'
      :error.message||'Something went wrong. Please try again.';
    showStatus(message,true);
  }
  finally{button.disabled=false;button.querySelector('span:first-child').textContent='Transcribe video'}
});
document.querySelector('#copy-button').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(transcript);document.querySelector('#copy-button').innerHTML='<span>✓</span> Copied';setTimeout(()=>document.querySelector('#copy-button').innerHTML='<span>▣</span> Copy',1600)}catch{showStatus('Clipboard access was blocked by the browser.',true)}});
document.querySelector('#download-button').addEventListener('click',()=>{const blob=new Blob([transcript],{type:'text/plain;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='transcript.txt';a.click();URL.revokeObjectURL(a.href)});
document.querySelector('#new-button').addEventListener('click',()=>{document.querySelector('#result').hidden=true;window.scrollTo({top:0,behavior:'smooth'})});
