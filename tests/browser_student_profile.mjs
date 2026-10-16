// Browser-only fixture check. Never authenticates to or changes real student data.
import {spawn, execFileSync} from 'node:child_process';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import assert from 'node:assert/strict';

const fixture = JSON.parse(execFileSync('python', ['-c', String.raw`
import json
from tests.test_education_student_information import EducationStudentInformationTests
x=EducationStudentInformationTests(); x.setUp()
try:
 s=dict(x.student,english_name='Example Student',marathi_name='नमुना विद्यार्थी',
        mobile='',aadhar='',height_cm=145,weight_kg=39,city='नांदेड',address='पत्ता\nदुसरी ओळ')
 s['custom_fields']={'लांब नोंद':('Complete teacher note. '*500)+'END_OF_FULL_NOTES',
                     'सुरक्षा चाचणी':'<img src=x onerror=alert(1)>'}
 x.current.student_json_data=json.dumps([s],ensure_ascii=False)
 x.authenticate()
 response=x.client.post('/api/education-student-info/detail',json={'record_id':8,'storage_index':0})
 assert response.status_code==200
 print(json.dumps(response.get_json(),ensure_ascii=False))
finally: x.doCleanups()
`], {encoding:'utf8'}));
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(fn, label) {
  for (let i=0;i<120;i++) {const result=await fn(); if(result) return result; await sleep(100);}
  throw Error('Timed out: '+label);
}
const directory=await mkdtemp(tmpdir()+'/student-a4-');
const port=9336, base='http://127.0.0.1:'+port;
const browser=spawn('/repl/tools/bin/chromium', [
  '--headless','--no-sandbox','--disable-dev-shm-usage','--disable-popup-blocking',
  '--remote-debugging-port='+port,'--remote-allow-origins=*','--user-data-dir='+directory,'about:blank'
], {stdio:'ignore'});
const sockets=[];
async function connect(url) {
  const ws=new WebSocket(url); sockets.push(ws);
  await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
  let id=0; const pending=new Map(), events=[];
  ws.onmessage=e=>{
    const m=JSON.parse(e.data);
    if(m.id) {
      const waiter=pending.get(m.id); if(!waiter) return;
      pending.delete(m.id); m.error?waiter.reject(Error(JSON.stringify(m.error))):waiter.resolve(m.result);
    } else events.forEach(callback=>callback(m));
  };
  const send=(method,params={})=>new Promise((resolve,reject)=>{
    const key=++id;pending.set(key,{resolve,reject});ws.send(JSON.stringify({id:key,method,params}));
  });
  const evaluate=async expression=>{
    const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true,userGesture:true});
    if(r.exceptionDetails) throw Error(JSON.stringify(r.exceptionDetails));
    return r.result.value;
  };
  return {send,evaluate,events};
}
try {
  await until(async()=>{try{return(await fetch(base+'/json/version')).ok;}catch{return false;}},'browser start');
  const page=await(await fetch(base+'/json/new?about:blank',{method:'PUT'})).json();
  const main=await connect(page.webSocketDebuggerUrl);
  main.events.push(async m=>{
    if(m.method!=='Fetch.requestPaused') return;
    const p=m.params;let data={success:true};
    if(p.request.url.endsWith('/auth')) data={authenticated:true};
    if(p.request.url.endsWith('/search')) data={students:[{...fixture.student,record_id:8,storage_index:0,match_type:'exact'}],academic_year:'ALL',ambiguous_classes:[]};
    if(p.request.url.endsWith('/detail')) data=fixture;
    await main.send('Fetch.fulfillRequest',{requestId:p.requestId,responseCode:200,
      responseHeaders:[{name:'Content-Type',value:'application/json'}],
      body:Buffer.from(JSON.stringify(data)).toString('base64')});
  });
  await main.send('Page.enable');await main.send('Runtime.enable');
  await main.send('Fetch.enable',{patterns:[{urlPattern:'*/api/education-student-info/*',requestStage:'Request'}]});
  await main.send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await main.send('Page.navigate',{url:'https://'+process.env.REPLIT_DEV_DOMAIN+'/dashboard?dept=SANTHA'});
  await until(()=>main.evaluate("typeof openEducationStudentInformation==='function' && typeof bootstrap!=='undefined'"),'feature script');
  await main.evaluate("document.getElementById('educationStudentInformationGlobalButton').click()");
  await until(()=>main.evaluate("document.getElementById('educationStudentInfoSearchPanel').style.display!=='none'"),'fixture gate');
  assert(await main.evaluate("document.getElementById('educationStudentInfoPreview').disabled"));
  await main.evaluate("document.getElementById('educationStudentInfoQuery').value='Example';document.getElementById('educationStudentInfoSearchButton').click()");
  await until(()=>main.evaluate("document.querySelector('#educationStudentInfoResults button')!==null"),'search');
  await main.evaluate("document.querySelector('#educationStudentInfoResults button').click()");
  await until(()=>main.evaluate("!document.getElementById('educationStudentInfoPreview').disabled"),'detail');
  assert.equal(await main.evaluate("(()=>{const d=[...document.querySelectorAll('#educationStudentInfoProfileFields dt')].find(x=>x.textContent==='मोबाइल नंबर');return d.nextElementSibling.textContent})()"),'');
  const shot=await main.send('Page.captureScreenshot',{format:'jpeg',quality:75});
  await writeFile('/tmp/student-profile-expanded.jpg',Buffer.from(shot.data,'base64'));
  await main.evaluate("window.__originalOpen=window.open;window.open=function(){return window.__previewWindow=window.__originalOpen.apply(window,arguments)};document.getElementById('educationStudentInfoPreview').click()");
  assert(await main.evaluate("!!window.__previewWindow"),await main.evaluate("document.getElementById('educationStudentInfoStatus').textContent"));
  assert(await main.evaluate("window.__previewWindow.document.body.textContent.includes('END_OF_FULL_NOTES')"));
  const popup=await until(async()=>{
    const targets=await(await fetch(base+'/json/list')).json();
    return targets.find(t=>t.type==='page'&&t.id!==page.id&&t.title.includes('Student Information'));
  },'preview target');
  const preview=await connect(popup.webSocketDebuggerUrl);await preview.send('Page.enable');
  assert.equal(await preview.evaluate("document.querySelectorAll('.field').length"),fixture.student.fields.length+fixture.student.custom_fields.length);
  assert(await preview.evaluate("document.querySelector('.sheet img')===null"));
  assert.equal(await preview.evaluate("(()=>{const d=[...document.querySelectorAll('.label')].find(x=>x.textContent==='मोबाइल नंबर');return d.nextElementSibling.textContent})()"),'');
  const pdf=await preview.send('Page.printToPDF',{preferCSSPageSize:true,printBackground:true});
  await writeFile('/tmp/student-profile-a4-check.pdf',Buffer.from(pdf.data,'base64'));
  await preview.evaluate("window.print=()=>window.__printed=true;document.querySelector('.toolbar button').click()");
  assert(await preview.evaluate("window.__printed===true"));
  await main.evaluate("window.open=function(){const w=window.__originalOpen.apply(window,arguments);if(w){window.__directPrint=w;w.print=()=>w.__printed=true}return w};document.getElementById('educationStudentInfoPrint').click()");
  await until(()=>main.evaluate("window.__directPrint && window.__directPrint.__printed===true"),'direct Print');
  await main.evaluate("window.open=()=>null;document.getElementById('educationStudentInfoPreview').click()");
  assert(await main.evaluate("document.getElementById('educationStudentInfoStatus').textContent.includes('popup')"));
  await main.send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await sleep(200);
  const bounds=await main.evaluate("(()=>{const r=document.querySelector('#educationStudentInformationModal .modal-dialog').getBoundingClientRect();return{left:r.left,right:r.right,width:innerWidth}})()");
  assert(bounds.left>=0&&bounds.right<=bounds.width+1);
  await main.evaluate("document.getElementById('educationStudentInfoQuery').dispatchEvent(new Event('input'))");
  assert(await main.evaluate("document.getElementById('educationStudentInfoPreview').disabled && document.getElementById('educationStudentInfoPrint').disabled"));
  console.log('Browser passed: complete selected dossier, blank values, responsive modal, safe text, A4 preview, long notes, both Print actions, blocked-popup feedback, stale-selection controls. API mocked only in test browser.');
} finally {
  for(const ws of sockets) ws.close(); browser.kill();await sleep(250);
  await rm(directory,{recursive:true,force:true}).catch(()=>{});
}
