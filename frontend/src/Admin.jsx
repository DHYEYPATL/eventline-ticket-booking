import { useState } from 'react'
import { currency, localDate, localInputTime } from './format.js'

function EventForm({ editing, pending, onSave, onClose }) {
  function submit(event) {
    event.preventDefault()
    const input = Object.fromEntries(new FormData(event.currentTarget))
    const body = {
      ...input,
      starts_at: new Date(input.starts_at).toISOString(),
      ...(!editing ? { seats_available: Number(input.seats_available) } : {}),
    }
    onSave(body)
  }

  return <form className="admin-form" onSubmit={submit}>
    <div className="section-heading"><div><p className="eyebrow">EVENT DETAILS</p>
      <h3>{editing ? 'Edit event' : 'Create event'}</h3></div>
      <button className="button secondary" type="button" onClick={onClose}>Close form</button>
    </div>
    <div className="admin-grid grid gap-4">
      <label>Event code<input name="code" pattern="[A-Za-z0-9][A-Za-z0-9_\\-]{0,31}" required
        defaultValue={editing?.code} maxLength={32} placeholder="AFTERHOURS-01"/></label>
      <label>Event name<input name="name" required defaultValue={editing?.name} maxLength={120}/></label>
      <label>Venue<input name="venue" required defaultValue={editing?.venue} maxLength={120}/></label>
      <label>Category<input name="category" list="event-categories" required defaultValue={editing?.category} maxLength={120}/></label>
      <datalist id="event-categories"><option>Concert</option><option>Conference</option><option>Sports</option><option>Theatre</option><option>Workshop</option></datalist>
      <label>Local date and time<input name="starts_at" type="datetime-local" required
        defaultValue={editing ? localInputTime(editing.starts_at) : ''}/></label>
      <label>Ticket price (₹)<input name="ticket_price" type="number" required min="0" max="1000000" step="0.01"
        defaultValue={editing?.ticket_price}/></label>
      {!editing && <label>Initial seats<input name="seats_available" type="number" required min="0" max="1000000" step="1"/></label>}
    </div>
    <button className="button primary" disabled={pending}>{pending ? 'Saving…' : editing ? 'Save changes' : 'Create event'}</button>
  </form>
}

export function AdminPanel({ events, pending, mutate }) {
  const [form, setForm] = useState(null)
  const [seats, setSeats] = useState(null)
  return <>
    <div className="section-heading"><div><p className="eyebrow">BACKSTAGE</p><h1>Manage events.</h1>
      <p className="muted">Set up events, change details and manage the remaining seats.</p></div>
      <button className="button primary" onClick={() => { setForm('new'); setSeats(null) }}>New event</button>
    </div>
    {form && <EventForm key={form === 'new' ? 'new' : form.id} editing={form === 'new' ? null : form}
      pending={pending} onClose={() => setForm(null)} onSave={async body => {
        const saved = await mutate(
          form === 'new' ? '/events' : `/events/${form.id}`,
          form === 'new' ? 'POST' : 'PUT',
          body,
          form === 'new' ? 'Event created.' : 'Event details updated.',
        )
        if (saved) setForm(null)
      }}/>}
    {!events.length && <div className="empty"><h3>No events to manage</h3><p>Create an event to open its booking page.</p></div>}
    <div className="booking-list">
      {events.map(event => <article className="admin-row" key={event.id}>
        <div className="admin-row-main">
          <div><p className="eyebrow">{event.code} / {event.category}</p><h3>{event.name}</h3>
            <p className="meta">{localDate.format(new Date(event.starts_at))} · {event.venue}</p></div>
          <div><strong>{event.seats_available} available</strong><p className="meta">{currency.format(event.ticket_price)} per ticket</p></div>
          <div className="admin-actions">
            <button className="button secondary" onClick={() => { setForm(event); setSeats(null); window.scrollTo(0, 0) }}>Edit</button>
            <button className="button secondary" aria-expanded={seats === event.id} onClick={() => setSeats(seats === event.id ? null : event.id)}>Add seats</button>
            <button className="button danger" disabled={pending} onClick={() => {
              if (window.confirm(`Archive “${event.name}”? Existing bookings remain in history.`)) {
                mutate(`/events/${event.id}`, 'DELETE', null, 'Event archived.')
                if (form?.id === event.id) setForm(null)
              }
            }}>Delete</button>
          </div>
        </div>
        {seats === event.id && <form className="ticket-form admin-seats" onSubmit={async submit => {
          submit.preventDefault()
          const body = { seats: Number(new FormData(submit.currentTarget).get('seats')) }
          if (await mutate(`/events/${event.id}/add-seats`, 'POST', body, 'Seats added.')) setSeats(null)
        }}>
          <label>Seats to add<input name="seats" type="number" required min="1" max="1000000" step="1"/></label>
          <button className="button primary" disabled={pending}>Save seats</button>
        </form>}
      </article>)}
    </div>
  </>
}
