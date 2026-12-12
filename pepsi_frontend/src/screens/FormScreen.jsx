import { useEffect, useRef, useState } from 'react'
import {
  requiredFormProgress,
  trackFormAbandon,
  trackFormStart,
  trackFormSubmit,
} from '../analytics'
import CtaButton from '../components/CtaButton'
import cassetteWeb from '../assets/images/home/web/cassette.png'
import headphoneWeb from '../assets/images/home/web/headphone.png'
import music1Web from '../assets/images/home/web/music-1.png'
import music2Web from '../assets/images/home/web/music-2.png'
import MobileLayerFx from '../components/MobileLayerFx'
import './FormScreen.css'

const PHONE_RE = /^\+92[0-9]{10}$/
/** ASCII / English email only — no non-English scripts */
const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/
/** Single English word only; max 10 characters; no spaces */
const NAME_MAX = 10
const NAME_RE = /^[A-Za-z]+$/

function sanitizeName(value) {
  const letters = value.replace(/[^A-Za-z]/g, '').slice(0, NAME_MAX)
  if (!letters) return ''
  // Display: First letter capital, rest lowercase
  return letters.charAt(0).toUpperCase() + letters.slice(1).toLowerCase()
}

function sanitizeEmail(value) {
  return value.replace(/[^A-Za-z0-9.@_%+-]/g, '').slice(0, 254)
}

const PACK_MAX = 10
const PACK_RE = /^\d{1,10}$/

function sanitizePackCode(value) {
  return value.replace(/\D/g, '').slice(0, PACK_MAX)
}

const INITIAL = {
  name: '',
  email: '',
  phone: '',
  packCode: '',
  privacyConsent: false,
  marketingOptIn: false,
  ageConfirmed: false,
}

/* Mobile mock: music TL, cassette TR, headphones BL, music notes BR */
const MOBILE_DECOS = [
  { src: music1Web, className: 'music-1' },
  { src: cassetteWeb, className: 'cassette' },
  { src: headphoneWeb, className: 'headphones-web' },
  { src: music2Web, className: 'music-2' },
]

const WEB_DECOS = [
  { src: music1Web, className: 'music-1' },
  { src: headphoneWeb, className: 'headphones-web' },
  { src: cassetteWeb, className: 'cassette' },
  { src: music2Web, className: 'music-2' },
]

export default function FormScreen({ onSubmit, onOpenTerms, onOpenPrivacy }) {
  const [values, setValues] = useState(INITIAL)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [openTip, setOpenTip] = useState(null)
  const [touched, setTouched] = useState({ phone: false })

  const valuesRef = useRef(values)
  const didSubmitRef = useRef(false)
  const isSubmittingRef = useRef(false)
  const abandonSentRef = useRef(false)
  const lastFieldRef = useRef('')
  valuesRef.current = values

  const noteField = (field) => {
    if (field && field !== 'marketingOptIn') {
      lastFieldRef.current = field === 'legalConsent' ? 'consent' : field
    }
  }

  const sendAbandonIfNeeded = () => {
    if (didSubmitRef.current || isSubmittingRef.current || abandonSentRef.current) {
      return
    }
    const { fields_filled } = requiredFormProgress(valuesRef.current)
    const lastField = lastFieldRef.current || 'unknown'
    // React Strict Mode remounts before any input — not a real abandon
    if (fields_filled === 0 && lastField === 'unknown') return

    abandonSentRef.current = true
    trackFormAbandon(valuesRef.current, lastFieldRef.current)
  }

  useEffect(() => {
    trackFormStart()
    const onPageHide = () => sendAbandonIfNeeded()
    window.addEventListener('pagehide', onPageHide)
    return () => {
      window.removeEventListener('pagehide', onPageHide)
      sendAbandonIfNeeded()
    }
  }, [])

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    if (type === 'checkbox') {
      setValues((prev) => ({ ...prev, [name]: checked }))
      return
    }

    if (name === 'name') {
      setValues((prev) => ({ ...prev, name: sanitizeName(value) }))
      return
    }

    if (name === 'email') {
      setValues((prev) => ({ ...prev, email: sanitizeEmail(value) }))
      return
    }

    if (name === 'phone') {
      let raw = value.replace(/\D/g, '')
      if (raw.startsWith('92')) raw = raw.slice(2)
      // Keep +92 locked; user fills the remaining 10 digits
      const digits = raw.slice(0, 10)
      setValues((prev) => ({ ...prev, phone: `+92${digits}` }))
      return
    }

    if (name === 'packCode') {
      setValues((prev) => ({ ...prev, packCode: sanitizePackCode(value) }))
      return
    }

    setValues((prev) => ({ ...prev, [name]: value }))
  }

  const nameTrimmed = values.name.trim()
  const isNameValid =
    nameTrimmed.length > 0 &&
    nameTrimmed.length <= NAME_MAX &&
    NAME_RE.test(nameTrimmed)

  // Digits after locked "+92" prefix (10 required)
  const phoneRest = values.phone.startsWith('+92')
    ? values.phone.slice(3).replace(/\D/g, '')
    : ''
  const isPhoneValid = PHONE_RE.test(values.phone.trim())
  const phoneTipMessage = !isPhoneValid
    ? phoneRest.length < 10
      ? `Needs 10 digits after +92 (${phoneRest.length}/10).`
      : 'Enter a valid Pakistani mobile, e.g. +92 3XXXXXXXXX.'
    : null

  const pack = values.packCode.trim()
  const isPackValid = PACK_RE.test(pack)

  /* Show ! only after blur, if still invalid */
  const showPhoneTip = touched.phone && Boolean(phoneTipMessage)

  const markTouched = (field) => {
    setTouched((prev) => ({ ...prev, [field]: true }))
  }

  const isFormReady =
    isNameValid &&
    EMAIL_RE.test(values.email.trim()) &&
    isPhoneValid &&
    isPackValid &&
    values.privacyConsent === true &&
    values.ageConfirmed === true

  const toggleTip = (id) => {
    setOpenTip((prev) => (prev === id ? null : id))
  }

  const validateName = (value) => {
    if (!value) {
      setError('Please enter your name.')
      return false
    }
    if (value.length > NAME_MAX) {
      setError(`Name must be ${NAME_MAX} characters or fewer.`)
      return false
    }
    if (!NAME_RE.test(value)) {
      setError('Name must be a single word using English letters only (no spaces).')
      return false
    }
    return true
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (isSubmitting || !isFormReady) return

    if (!validateName(nameTrimmed)) return
    if (!EMAIL_RE.test(values.email.trim())) {
      setError('Enter a valid English email address (letters, numbers, and @ . _ % + - only).')
      return
    }
    if (!PHONE_RE.test(values.phone.trim())) {
      setError('Enter a valid Pakistani mobile number, e.g. +92 3XXXXXXXXX.')
      return
    }
    if (!PACK_RE.test(values.packCode.trim())) {
      setError('Please enter your pack code.')
      return
    }
    if (!values.privacyConsent || !values.ageConfirmed) {
      setError(
        'Please confirm you are over 18 and agree to the Terms & Conditions and Privacy Notice.',
      )
      return
    }

    setError('')
    setIsSubmitting(true)
    isSubmittingRef.current = true
    try {
      await onSubmit({
        ...values,
        name: nameTrimmed,
      })
      didSubmitRef.current = true
      isSubmittingRef.current = false
      trackFormSubmit(values.marketingOptIn)
    } catch (err) {
      isSubmittingRef.current = false
      setError(err.message || 'Something went wrong. Please try again.')
      setIsSubmitting(false)
    }
  }

  return (
    <section className="form-screen">
      <MobileLayerFx />
      <div className="form-stage">
        {MOBILE_DECOS.map((deco) => (
          <span
            key={`m-${deco.className}`}
            className={`form-stage__deco form-stage__deco--mobile form-stage__deco--${deco.className}`}
            aria-hidden="true"
          >
            <img src={deco.src} alt="" />
          </span>
        ))}

        {WEB_DECOS.map((deco) => (
          <span
            key={`w-${deco.className}`}
            className={`form-stage__deco form-stage__deco--web form-stage__deco--${deco.className}`}
            aria-hidden="true"
          >
            <img src={deco.src} alt="" />
          </span>
        ))}

        <form className="form-panel" onSubmit={handleSubmit}>
          <h1 className="form-panel__title">ENTER YOUR DETAILS</h1>
          <p className="form-panel__subtitle">
            Drop your details so Young Stunners can cook up your personalized video.
          </p>

          <div className="form-fields">
            <label className="form-field">
              <span className="form-field__label">FIRST NAME:</span>
              <input
                className="form-field__input"
                type="text"
                name="name"
                value={values.name}
                onChange={handleChange}
                onFocus={() => noteField('name')}
                autoComplete="given-name"
                maxLength={NAME_MAX}
                pattern="[A-Za-z]+"
                title="One English word only, up to 10 characters, no spaces"
                placeholder="Ahmad"
                required
                disabled={isSubmitting}
              />
            </label>

            <label className="form-field">
              <span className="form-field__label">EMAIL ADDRESS:</span>
              <input
                className="form-field__input"
                type="email"
                name="email"
                value={values.email}
                onChange={handleChange}
                onFocus={() => noteField('email')}
                autoComplete="email"
                maxLength={254}
                inputMode="email"
                title="English letters and numbers only"
                placeholder="example@mail.com"
                required
                disabled={isSubmitting}
              />
            </label>

            <label className="form-field">
              <span className="form-field__label">PHONE NUMBER:</span>
              <div className="form-field__control">
                <input
                  className={`form-field__input${showPhoneTip ? ' form-field__input--with-tip' : ''}`}
                  type="tel"
                  name="phone"
                  value={values.phone}
                  onChange={handleChange}
                  onFocus={() => {
                    noteField('phone')
                    setValues((prev) =>
                      prev.phone ? prev : { ...prev, phone: '+92' },
                    )
                  }}
                  onBlur={() => markTouched('phone')}
                  autoComplete="tel"
                  inputMode="tel"
                  placeholder="+92 3XXXXXXXXX"
                  required
                  disabled={isSubmitting}
                />
                {showPhoneTip ? (
                  <button
                    type="button"
                    className={`form-field__tip-btn${openTip === 'phone' ? ' is-open' : ''}`}
                    aria-label="Phone number help"
                    aria-expanded={openTip === 'phone'}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={(e) => {
                      e.preventDefault()
                      toggleTip('phone')
                    }}
                  >
                    !
                    <span className="form-field__tip" role="tooltip">
                      {phoneTipMessage}
                    </span>
                  </button>
                ) : null}
              </div>
            </label>

            <label className="form-field">
              <span className="form-field__label">ENTER PACK CODE:</span>
              <div className="form-field__control">
                <input
                  className="form-field__input"
                  type="text"
                  name="packCode"
                  value={values.packCode}
                  onChange={handleChange}
                  onFocus={() => noteField('packCode')}
                  maxLength={PACK_MAX}
                  inputMode="numeric"
                  pattern="[0-9]*"
                  autoComplete="off"
                  required
                  disabled={isSubmitting}
                />
              </div>
            </label>
          </div>

          <div className="form-consents">
            <label className="form-consent">
              <input
                type="checkbox"
                name="legalConsent"
                checked={values.privacyConsent && values.ageConfirmed}
                onFocus={() => noteField('legalConsent')}
                onChange={(e) => {
                  noteField('legalConsent')
                  const checked = e.target.checked
                  setValues((prev) => ({
                    ...prev,
                    privacyConsent: checked,
                    ageConfirmed: checked,
                  }))
                }}
                required
                disabled={isSubmitting}
              />
              <span>
                I confirm that I am over 18 years old, have read and agree to the{' '}
                <button type="button" className="form-consent__link" onClick={onOpenTerms}>
                  Terms &amp; Conditions
                </button>
                , and consent to the use of my personal data as per the{' '}
                <button type="button" className="form-consent__link" onClick={onOpenPrivacy}>
                  Privacy Notice
                </button>
                . I have the option to opt out anytime.
                <span className="form-consent__required"> *</span>
              </span>
            </label>

            <label className="form-consent">
              <input
                type="checkbox"
                name="marketingOptIn"
                checked={values.marketingOptIn}
                onChange={handleChange}
                disabled={isSubmitting}
              />
              <span>
                I consent to receiving product information and promotional offers from PepsiCo,
                electronically, including SMS and WhatsApp.
              </span>
            </label>
          </div>

          {error ? <p className="form-panel__error">{error}</p> : null}

          <div className="form-panel__cta">
            <CtaButton
              type="submit"
              disabled={!isFormReady || isSubmitting}
              className={isFormReady && !isSubmitting ? 'cta-btn--ready' : ''}
            />
          </div>
        </form>
      </div>
    </section>
  )
}
