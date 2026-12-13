import { useState } from 'react'
import { canBook, currency, day, localDate, month } from './format.js'

export const emptyFilters = {
  name: '', venue: '', category: '', date_from: '', date_to: '', min_price: '', max_price: '',
}

const filterFields = [
  ['name', 'Event name', 'text', 'e.g. After Hours'],
  ['venue', 'Venue', 'text', 'e.g. The Courtyard'],
  ['category', 'Category', 'text', 'e.g. Concert'],
  ['date_from', 'From date', 'date'], ['date_to', 'Through date', 'date'],
  ['min_price', 'Min price (₹)', 'number', '0'], ['max_price', 'Max price (₹)', 'number', 'Any'],
]

export function Hero() {
  return <section className="hero">
    <div className="hero-copy">
      <p className="eyebrow"><span className="pulse" aria-hidden="true"/> THE EVENT EDIT</p>
      <h1>Good plans<br/>start <em>here.</em></h1>
      <p>Find something worth showing up for. Grab your tickets and make a night of it.</p>
    </div>
    <div className="hero-art" aria-hidden="true">
      <div className="hero-ticket"><span className="ticket-meta">EVENTLINE / 001</span><strong>ADMIT<br/>ONE<span>.</span></strong><div className="ticket-stub"><i/><b>✳</b></div></div>
    </div>
  </section>
}

export function Filters({ initial = emptyFilters, onChange, busy }) {
  const [fields, setFields] = useState(initial)
  return <form className="filters rounded-2xl" onSubmit={event => {
    event.preventDefault()
    onChange(fields)
  }}>
    <div className="filter-top"><p className="eyebrow">MAKE IT YOUR KIND OF PLAN</p>
      <button type="button" className="text-button" disabled={busy} onClick={() => {
        setFields(emptyFilters)
        onChange(emptyFilters)
      }}>Clear filters</button>
    </div>
    <div className="filter-grid grid gap-3">
      {filterFields.map(([key, label, type, placeholder]) => (
        <label key={key}>{label}
          <input type={type} name={key} value={fields[key]} placeholder={placeholder}
            onChange={event => setFields({ ...fields, [key]: event.target.value })}
            {...(type === 'number' ? { min: 0, max: 1_000_000, step: '0.01' } : { maxLength: 120 })}/>
        </label>
      ))}
      <button className="button primary" disabled={busy}>{busy ? 'Searching…' : 'Search events'}</button>
    </div>
  </form>
}

function categoryTheme(category) {
  const key = category.toLowerCase()
  return { concert: ['plum', '♫'], conference: ['mint', '↗'], sports: ['amber', '◈'],
    theatre: ['coral', '✦'], workshop: ['blue', '◫'] }[key] ?? ['blue', '✳']
}

export function EventCard({ event, now, selected, onSelect, onBook, pending }) {
  const [quantity, setQuantity] = useState('1')
  const [theme, glyph] = categoryTheme(event.category)
  const start = new Date(event.starts_at)
  const available = canBook(event, now)
  const started = start.getTime() <= now
  const buttonLabel = started ? 'Event started' : available ? 'Book' : 'Sold out'

  return <article className="event-card">
    <div className={`event-art ${theme}`}>
      <span className="date-tile"><b>{day.format(start)}</b><span>{month.format(start)}</span></span>
      <span className="event-glyph" aria-hidden="true">{glyph}</span>
      <span className="event-code">{event.code}</span>
    </div>
    <div className="event-content">
      <p className="eyebrow">{event.category}</p>
      <h3>{event.name}</h3>
      <p className="meta">{event.venue} <span aria-hidden="true">·</span> {localDate.format(start)}</p>
      <div className="event-bottom">
        <div><strong className="price">{currency.format(event.ticket_price)}</strong>
          <p className="meta">{event.seats_available} {event.seats_available === 1 ? 'seat' : 'seats'} left</p></div>
        <button className="button primary" disabled={!available || pending} onClick={() => {
          setQuantity('1')
          onSelect(selected ? null : event.id)
        }} aria-expanded={selected}>{selected ? 'Close' : buttonLabel}</button>
      </div>
      {selected && available && <form className="ticket-form" onSubmit={submit => {
        submit.preventDefault()
        onBook(event, Number(quantity))
      }}>
        <label>Tickets<input type="number" min={1} max={Math.min(event.seats_available, 1_000_000)}
          value={quantity} required onChange={change => setQuantity(change.target.value)}/></label>
        <button className="button secondary" disabled={pending}>{pending ? 'Booking…' : 'Confirm booking'}</button>
      </form>}
    </div>
  </article>
}

export function Bookings({ items, now, pending, onCancel }) {
  if (!items.length) return <div className="empty"><span aria-hidden="true">◎</span><h3>No bookings yet</h3>
    <p>Once you book an event, your tickets will show up here.</p></div>
  return <div className="booking-list">
    {items.map(item => <article className="booking-row" key={item.id}>
      <div className="booking-ref"><span className="eyebrow">BOOKING</span><strong>#{String(item.id).padStart(4, '0')}</strong></div>
      <div><h3>{item.event_name}</h3><p className="meta">{item.event_venue} · {localDate.format(new Date(item.event_starts_at))}</p>
        {item.event_archived && <p className="meta">Event archived by the organizer.</p>}</div>
      <div><strong>{currency.format(item.total_price)}</strong><p className="meta">{item.tickets} {item.tickets === 1 ? 'ticket' : 'tickets'}</p></div>
      <div className="booking-actions">
        <span className={`pill ${item.status}`}>{item.status}</span>
        {item.can_cancel && Date.parse(item.event_starts_at) > now &&
          <button className="button secondary" disabled={pending} onClick={() => onCancel(item)}>Cancel booking</button>}
      </div>
    </article>)}
  </div>
}
