interface Field {
  key: string
  label: string
  value?: string | null
  type?: 'date' | 'url'
  optional?: boolean
}

/** Native modal semantics, Escape handling, tab containment and focus return. */
export function review(title: string, task: string, fields: Field[]) {
  return new Promise<Record<string,string> | null>(resolve => {
    const dialog=document.createElement('dialog')
    dialog.className='review-sheet'
    dialog.setAttribute('aria-labelledby','sheet-title')
    const form=document.createElement('form')
    form.method='dialog'
    const heading=document.createElement('h2')
    heading.id='sheet-title'
    heading.textContent=title
    const context=document.createElement('p')
    context.textContent=task
    form.append(heading,context)
    for(const field of fields){
      const label=document.createElement('label')
      label.textContent=field.label+(field.optional?' (facultatif)':'')
      const input=document.createElement('input')
      input.className='form-input'
      input.name=field.key
      input.type=field.type||'text'
      input.value=field.value||''
      input.required=!field.optional
      if(!field.type&&!field.optional)input.pattern='.*\\S.*'
      if(field.type==='url')input.pattern='https?://.+'
      label.append(input)
      form.append(label)
    }
    const buttons=document.createElement('div')
    const cancel=document.createElement('button')
    cancel.type='button'
    cancel.className='btn btn-secondary'
    cancel.textContent='Annuler'
    cancel.onclick=()=>dialog.close()
    const confirm=document.createElement('button')
    confirm.className='btn btn-primary'
    confirm.value='approve'
    confirm.textContent=title
    buttons.append(cancel,confirm)
    form.append(buttons)
    dialog.append(form)
    document.body.append(dialog)
    dialog.onclose=()=>{
      const values:Record<string,string>={}
      new FormData(form).forEach((value,key)=>{values[key]=String(value).trim()})
      dialog.remove()
      resolve(dialog.returnValue==='approve'?values:null)
    }
    dialog.showModal()
  })
}
