/**
 * GA4 custom form funnel (disable Enhanced measurement → Form interactions
 * in GA4 Admin to avoid duplicate auto form_start / form_submit).
 */

const REQUIRED_STEPS = 5

const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/
const PHONE_RE = /^\+92[0-9]{10}$/
const NAME_MAX = 10
const NAME_RE = /^[A-Za-z]+$/
const PACK_RE = /^\d{1,10}$/

export function trackEvent(eventName, params = {}) {
  if (typeof window.gtag !== 'function') return
  window.gtag('event', eventName, params)
}

/** Required fields only — marketing opt-in does not affect progress. */
export function requiredFormProgress(values) {
  const nameTrimmed = (values.name || '').trim()
  const nameOk =
    nameTrimmed.length > 0 &&
    nameTrimmed.length <= NAME_MAX &&
    NAME_RE.test(nameTrimmed)
  const emailOk = EMAIL_RE.test((values.email || '').trim())
  const phoneOk = PHONE_RE.test((values.phone || '').trim())
  const packOk = PACK_RE.test((values.packCode || '').trim())
  const consentOk =
    values.privacyConsent === true && values.ageConfirmed === true

  const fieldsFilled = [nameOk, emailOk, phoneOk, packOk, consentOk].filter(
    Boolean,
  ).length
  const progressPercent = Math.round((fieldsFilled / REQUIRED_STEPS) * 100)

  return {
    fields_filled: fieldsFilled,
    progress_percent: progressPercent,
  }
}

export function trackFormStart() {
  trackEvent('form_start', { form_id: 'video_entry' })
}

export function trackFormSubmit(marketingOptIn) {
  trackEvent('form_submit', {
    form_id: 'video_entry',
    marketing_opt_in: Boolean(marketingOptIn),
  })
}

export function trackFormAbandon(values, lastField) {
  const { fields_filled, progress_percent } = requiredFormProgress(values)
  trackEvent('form_abandon', {
    form_id: 'video_entry',
    fields_filled,
    progress_percent,
    last_field: lastField || 'unknown',
  })
}