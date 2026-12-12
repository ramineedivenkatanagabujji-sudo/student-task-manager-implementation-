const form = document.querySelector('#task-form');
const list = document.querySelector('#tasks');
const filter = document.querySelector('#filter');
let tasks = [];
async function api(path, method='GET', body) {
  const options = {method};
  if (body !== undefined) { options.headers = {'Content-Type':'application/json'}; options.body = JSON.stringify(body); }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed.');
  return data;
}
function message(text, error=false) {
  const el = document.querySelector('#message'); el.textContent = text; el.classList.toggle('error', error);
}
function render() {
  document.querySelector('#total').textContent = tasks.length;
  document.querySelector('#pending').textContent = tasks.filter(t=>!t.completed).length;
  document.querySelector('#completed').textContent = tasks.filter(t=>t.completed).length;
  const visible = tasks.filter(t=>filter.value==='all' || (filter.value==='completed' ? t.completed : !t.completed));
  list.replaceChildren();
  document.querySelector('#empty').hidden = visible.length > 0;
  for (const task of visible) {
    const li = document.createElement('li'); li.classList.toggle('done',task.completed);
    const check = document.createElement('input'); check.type='checkbox'; check.checked=task.completed; check.setAttribute('aria-label',`Mark ${task.title} ${task.completed?'pending':'completed'}`);
    check.addEventListener('change',async()=>{
      check.disabled=true;
      try { await api(`/api/tasks/${task.id}`,'PATCH',{completed:check.checked}); await load(); message('Task updated.'); }
      catch(e){check.checked=task.completed;message(e.message,true);} finally {check.disabled=false;}
    });
    const info=document.createElement('div');info.className='info';
    const title=document.createElement('strong');title.textContent=task.title;
    const date=document.createElement('small');date.textContent=`Due ${task.due_date} · ${task.completed?'Completed':'Pending'}`;
    info.append(title,date);
    const priority=document.createElement('span');priority.className=`priority ${task.priority}`;priority.textContent=task.priority;
    const del=document.createElement('button');del.className='delete';del.textContent='Delete';del.setAttribute('aria-label',`Delete ${task.title}`);
    del.addEventListener('click',async()=>{
      if(!confirm(`Delete ${task.title}?`))return;
      del.disabled=true;
      try {await api(`/api/tasks/${task.id}`,'DELETE');await load();message('Task deleted.');}catch(e){message(e.message,true);}finally{del.disabled=false;}
    });
    li.append(check,info,priority,del);list.append(li);
  }
}
async function load(){ tasks=await api('/api/tasks');render(); }
filter.addEventListener('change',render);
form.addEventListener('submit',async event=>{
  event.preventDefault();const submit=form.querySelector('button');submit.disabled=true;
  try{await api('/api/tasks','POST',Object.fromEntries(new FormData(form)));form.reset();await load();message('Task added successfully.');}
  catch(e){message(e.message,true);}finally{submit.disabled=false;}
});
load().catch(e=>message(e.message,true));
