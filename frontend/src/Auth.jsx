import { useState } from 'react'
import { createClient } from './api.js'

const authApi = createClient(null, () => {})

export function Brand() {
  return <span className="brand"><span className="brand-icon" aria-hidden="true">E</span> Eventline<span className="brand-period">.</span></span>
}

export function Auth({ onLogin, expired }) {
  const [register, setRegister] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [created, setCreated] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const body = Object.fromEntries(new FormData(event.currentTarget))
    setPending(true)
    setError('')
    try {
      if (register) {
        await authApi('/auth/register', { method: 'POST', body })
        setRegister(false)
        setCreated(true)
      } else {
        onLogin(await authApi('/auth/login', { method: 'POST', body }))
      }
    } catch (reason) {
      setError(reason.message)
    } finally {
      setPending(false)
    }
  }

  return <main className="shell auth-layout">
    <section className="auth-art">
      <Brand />
      <div className="auth-head">
        <p className="eyebrow">THE GOOD KIND OF GOING OUT</p>
        <h1>Go where<br/>it’s <em>happening.</em></h1>
        <p>From late-night sets to afternoon talks, your next plan starts with a ticket.</p>
      </div>
      <div className="auth-ticket" aria-hidden="true"><span>ADMIT<br/>GOOD TIMES</span><span>✳</span></div>
      <span className="auth-foot">EVENTLINE / YOUR PLANS, SORTED</span>
    </section>
    <section className="auth-panel" aria-labelledby="auth-title">
      <p className="eyebrow">{register ? 'FIRST TIME HERE?' : 'THE DOOR IS OPEN'}</p>
      <h2 id="auth-title">{register ? 'Create an account' : 'Sign in'}</h2>
      <p className="muted">{register ? 'A few details and you’re in.' : 'Sign in to explore events and manage your tickets.'}</p>
      {created && <p className="notice" role="status">Account created. You can sign in now.</p>}
      {!created && expired && <p className="notice" role="status">Your session ended. Sign in to get back to your plans.</p>}
      {error && <p className="notice error" role="alert">{error}</p>}
      <form className="form-stack" onSubmit={submit} key={String(register)}>
        <label>Email<input name="email" type="email" autoComplete="email" required maxLength={254} placeholder="you@example.com"/></label>
        <label>Password<input name="password" type="password" required minLength={register ? 12 : 1}
          maxLength={128} autoComplete={register ? 'new-password' : 'current-password'}
          placeholder={register ? 'At least 12 characters' : 'Your password'}/></label>
        <button className="button primary" disabled={pending}>{pending ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
      </form>
      <p className="muted">{register ? 'Already have an account?' : 'New to Eventline?'}{' '}
        <button type="button" className="text-button" disabled={pending} onClick={() => {
          setRegister(!register)
          setError('')
          setCreated(false)
        }}>{register ? 'Sign in instead' : 'Create an account'}</button>
      </p>
    </section>
  </main>
}
