import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { AdminPanel } from './Admin.jsx'
import { Auth, Brand } from './Auth.jsx'
import { Bookings, emptyFilters, EventCard, Filters, Hero } from './Events.jsx'
import { createClient } from './api.js'
import { filterQuery } from './format.js'
import './style.css'

const TOKEN_KEY = 'eventline.session'

function useResource(api, path, revision) {
  const [result, setResult] = useState({ path: '', items: [], loading: true, error: '' })
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({
      path, items: previous.path === path ? previous.items : [], loading: true, error: '',
    }))
    api(path, { signal: controller.signal }).then(items => {
      if (!controller.signal.aborted) setResult({ path, items, loading: false, error: '' })
    }).catch(error => {
      if (!controller.signal.aborted) setResult({ path, items: [], loading: false, error: error.message })
    })
    return () => controller.abort()
  }, [api, path, revision])
  return result.path === path ? result : { items: [], loading: true, error: '' }
}

function Workspace({ api, user, onLogout }) {
  const [page, setPage] = useState('events')
  const [fields, setFields] = useState(emptyFilters)
  const [revision, setRevision] = useState(0)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [selected, setSelected] = useState(null)
  const [now, setNow] = useState(Date.now)
  const query = filterQuery(fields)
  const path = page === 'bookings' ? '/bookings/me' : page === 'admin' ? '/events/manage'
    : query.size ? `/events/search?${query}` : '/events'
  const { items, loading, error: readError } = useResource(api, path, revision)

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  function go(next) {
    setPage(next)
    setMessage('')
    setError('')
    setSelected(null)
  }

  async function mutate(endpoint, method, body, success) {
    setPending(true)
    setMessage('')
    setError('')
    try {
      await api(endpoint, { method, body })
      setMessage(success)
      setRevision(value => value + 1)
      return true
    } catch (reason) {
      setError(reason.message)
      if (endpoint.endsWith("/book") || endpoint.endsWith("/cancel")) setRevision(value => value + 1)
      return false
    } finally {
      setPending(false)
    }
  }

  return <>
    <a href="#main" className="skip">Skip to content</a>
    <header className="site-header">
      <div className="shell nav-wrap">
        <button className="brand-button" onClick={() => go('events')} aria-label="Eventline home"><Brand/></button>
        <nav aria-label="Main navigation" className="nav-links">
          {[['events', 'Explore'], ['bookings', 'My bookings'], ...(user.role === 'admin' ? [['admin', 'Admin']] : [])]
            .map(([key, label]) => <button key={key} aria-current={page === key ? 'page' : undefined}
              onClick={() => go(key)}>{label}</button>)}
        </nav>
        <div className="account"><span title={user.email}>{user.role === 'admin' ? 'Admin' : user.email}</span>
          <button className="button secondary" onClick={onLogout}>Sign out</button></div>
      </div>
    </header>
    <main className="shell workspace" id="main">
      {page === 'events' && <><Hero/><Filters initial={fields} busy={loading} onChange={next => {
        setFields(next); setRevision(value => value + 1); setSelected(null); setError(''); setMessage('')
      }}/></>}
      {page === 'events' && <div className="section-heading" id="event-results"><div>
        <p className="eyebrow">ON THE CALENDAR</p><h2>{query.size ? 'Search results' : 'Upcoming events'}.</h2></div>
        {!loading && !readError && <span className="count">{items.length} {items.length === 1 ? 'event' : 'events'}</span>}
      </div>}
      {page === 'bookings' && <div className="section-heading"><div><p className="eyebrow">YOUR TICKET WALLET</p>
        <h1>My bookings.</h1><p className="muted">See what’s coming up and manage your reservations.</p></div></div>}
      {message && <p className="notice" role="status">{message}</p>}
      {(error || readError) && <p className="notice error" role="alert">{error || readError}{readError && <>
        {' '}<button className="text-button" onClick={() => setRevision(value => value + 1)}>Try again</button></>}</p>}
      {loading && <p className="loading" role="status">Loading {page === 'bookings' ? 'your bookings' : 'events'}…</p>}
      {!readError && (!loading || items.length > 0) && <>
        {page === 'events' && (items.length ?
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{items.map(event => <EventCard key={event.id} event={event}
            selected={selected === event.id} onSelect={setSelected} now={now} pending={pending}
            onBook={async (item, tickets) => {
              if (await mutate(`/events/${item.id}/book`, 'POST', { tickets }, 'Tickets booked. Find them in My bookings.')) setSelected(null)
            }}/>)}</div>
          : <div className="empty"><span aria-hidden="true">✳</span><h3>No matching events</h3>
            <p>Try a different name, a wider date range or fewer filters.</p></div>)}
        {page === 'bookings' && <Bookings items={items} now={now} pending={pending} onCancel={item => {
          if (window.confirm(`Cancel your booking for “${item.event_name}”?`)) {
            mutate(`/bookings/${item.id}/cancel`, 'POST', null, 'Booking cancelled. The seats were released.')
          }
        }}/>}
        {page === 'admin' && <AdminPanel events={items} pending={pending} mutate={mutate}/>}
      </>}
    </main>
    <footer className="shell footer"><Brand/><span>THE TICKET TO A GOOD PLAN.</span></footer>
  </>
}

function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY))
  const [user, setUser] = useState(null)
  const [expired, setExpired] = useState(false)
  const [startError, setStartError] = useState('')

  const endSession = useCallback((didExpire = false) => {
    sessionStorage.removeItem(TOKEN_KEY)
    setUser(null)
    setToken(null)
    setStartError('')
    setExpired(didExpire)
  }, [])
  const api = useMemo(() => createClient(token, () => endSession(true)), [token, endSession])

  useEffect(() => {
    if (!token || user) return
    const controller = new AbortController()
    api('/auth/me', { signal: controller.signal }).then(account => {
      if (!controller.signal.aborted) setUser(account)
    }).catch(error => {
      if (!controller.signal.aborted && error.status !== 401) setStartError(error.message)
    })
    return () => controller.abort()
  }, [api, token, user])

  if (token && !user) return <main className="shell startup"><Brand/>
    {startError ? <><p className="notice error" role="alert">{startError}</p>
      <button className="button secondary" onClick={() => endSession()}>Return to sign in</button></>
      : <p role="status">Opening your ticket wallet…</p>}</main>
  if (!token) return <Auth expired={expired} onLogin={session => {
    sessionStorage.setItem(TOKEN_KEY, session.access_token)
    setToken(session.access_token)
    setUser(session.user)
    setExpired(false)
  }}/>
  return <Workspace api={api} user={user} onLogout={async () => {
    try {
      await api('/auth/logout', { method: 'POST' })
    } catch (error) {
      if (error.status !== 401) window.alert('The server could not revoke this session. This tab will still sign out.')
    } finally {
      endSession()
    }
  }}/>
}

createRoot(document.getElementById('root')).render(<App/>)
