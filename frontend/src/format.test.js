import { test } from 'node:test'
import assert from 'node:assert/strict'
import { dateFilter, describeError, filterQuery, canBook } from './format.js'

test('date filters include the selected local calendar day', () => {
  const from = new Date(dateFilter('2027-01-08'))
  const until = new Date(dateFilter('2027-01-08', true))
  assert.equal(from.getDate(), 8)
  assert.equal(from.getHours(), 0)
  assert.equal(until.getDate(), 8)
  assert.equal(until.getHours(), 23)
  assert.equal(until.getMilliseconds(), 999)
})
test('only meaningful filters are sent; zero remains a valid price', () => {
  const result = filterQuery({ name: ' jazz ', venue: ' ', category: '', min_price: '0', max_price: '50.50' })
  assert.equal(result.get('name'), 'jazz')
  assert.equal(result.get('min_price'), '0')
  assert.equal(result.get('max_price'), '50.50')
  assert.equal(result.has('venue'), false)
})
test('server validation errors point to the field and friendly reason', () => {
  assert.equal(describeError({ detail: [{ loc: ['body', 'tickets'], msg: 'Must be positive' }] }),
    'tickets: Must be positive')
  assert.equal(describeError({ detail: 'Sold out' }), 'Sold out')
})
test('zero stock and the exact start time are both non-bookable', () => {
  const start = Date.parse('2027-01-01T12:00:00Z')
  const event = { starts_at: '2027-01-01T12:00:00Z', seats_available: 3 }
  assert.equal(canBook(event, start - 1), true)
  assert.equal(canBook(event, start), false)
  assert.equal(canBook({ ...event, seats_available: 0 }, start - 1), false)
})
