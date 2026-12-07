import './TermsConditions.css'

const PRIVACY_URL =
  'https://platformassets.wspprod.com/pepsiredemptionpolicy-static/privacypolicy-eng.html'

export default function TermsConditions({ modal = true } = {}) {
  return (
    <section className={`terms${modal ? ' terms--modal' : ''}`}>
      {modal ? null : <h1 className="terms__title">Terms &amp; Conditions</h1>}
      <p className="terms__lead">
        By entering into the activity, the participant (you, your) agrees to be bound by the
        following Terms &amp; Conditions:
      </p>

      <h2 className="terms__heading">About the Challenge</h2>
      <ol className="terms__list terms__list--clauses">
        <li>The Activity is operated by Pepsi-Cola International Pvt Ltd.</li>
        <li>
          The activity runs from 1st December 2026 to 31st December 2026 (or until stock lasts).
          The Activity is not sponsored, endorsed, administered by or associated with any social
          media site on which it is hosted. Entries received after the closing date will not be
          processed.
        </li>
      </ol>

      <h2 className="terms__heading">How to enter</h2>
      <ol className="terms__list terms__list--clauses" start={3}>
        <li>
          Entry to the Activity is voluntary. To enter into the activity, you must:
          <ol className="terms__list terms__list--roman" type="i">
            <li>
              Purchase the limited edition Pepsi x Young Stunners box from the Foodpanda website
              and application. *Offer is valid in Karachi, Lahore &amp; Islamabad only
            </li>
            <li>Scan the QR code inside purchased box.</li>
            <li>
              Fill out the required information in the link on the microsite including your name,
              phone number and email.
            </li>
            <li>
              Once submitted your video with your customised RAP Young Stunners will be instantly
              received on the site (as per the information provided in clause 3(iii)).
            </li>
          </ol>
        </li>
        <li>
          You may make one entry per purchase of Pepsi x Young Stunners, multiple entries are
          permitted for each purchase,
        </li>
        <li>
          The participant hereby agrees that the participant shall not replicate/amend/use the
          provided rap for any other individual other than himself.
        </li>
        <li>
          The participants will receive an Ai generated video with their name incorporated into the
          Young Stunners rap.
        </li>
      </ol>

      <h2 className="terms__heading">Eligibility</h2>
      <ol className="terms__list terms__list--clauses" start={7}>
        <li>
          The Activity is open to individuals who are resident in Pakistan and aged 18 years and
          above holding a valid CNIC number. When entering the Activity, you must use your real
          name.
        </li>
        <li>
          Employees and those of our affiliates, agents or distributors (including any promotion
          partners or prize providers) and their respective immediate family and household members
          are not permitted to participate in the Activity.
        </li>
        <li>
          We reserve the right to exclude or disqualify any entry which we consider does not comply
          with these Terms &amp; Conditions or any participant who has acted in an unfair,
          fraudulent or misleading manner or otherwise in breach of these Terms &amp; Conditions.
        </li>
        <li>
          The video shall not contain any obscenity, political affiliations, nudity or any element
          against the social and cultural norms of Pakistan.
        </li>
        <li>
          You must confirm that you are 18 years &amp; above, and accept the Ts&amp;Cs. &ldquo;I
          consent to processing of my personal data as per PepsiCo Pakistan,{' '}
          <a href={PRIVACY_URL} target="_blank" rel="noopener noreferrer">
            Privacy Notice
          </a>
          &rdquo;.
        </li>
      </ol>

      <h2 className="terms__heading">Limitation of liability</h2>
      <ol className="terms__list terms__list--clauses" start={12}>
        <li>
          Your entry or participation in the Activity is at your own risk. To the maximum extent
          permitted by law, we shall not be liable for any injury or loss arising out of your
          participation in the Activity, your inability to participate in the Activity. We accept no
          responsibility for entries not successfully completed due to a technical fault,
          malfunction or failure of any kind.
        </li>
      </ol>

      <h2 className="terms__heading">Ownership of entries</h2>
      <ol className="terms__list terms__list--clauses" start={13}>
        <li>
          By entering the Activity and receiving the video (Content) in relation to the Activity:
          <ol className="terms__list terms__list--alpha" type="a">
            <li>
              you agree that we can re-post, publicise and otherwise use such Content via any
              social media network or platform, including our websites;
            </li>
            <li>
              you confirm that:
              <ol className="terms__list terms__list--roman" type="i">
                <li>
                  you own and control all of the rights in the Content and you have the right to
                  use and submit the same;
                </li>
                <li>
                  you have obtained appropriate consent from anyone featured or mentioned in the
                  Content and that the Content (and our use of it pursuant to these Terms &amp;
                  Conditions) does not and will not infringe the rights of any individual or
                  business (including any intellectual property rights, moral rights, right to
                  privacy or confidentiality);
                </li>
                <li>
                  your entry does not violate any applicable law and does not contain anything
                  which is obscene, indecent, untrue, misleading, defamatory or derogatory in any
                  way or which would incite crime or public disorder.
                </li>
              </ol>
            </li>
          </ol>
        </li>
      </ol>

      <h2 className="terms__heading">Publicity and data protection</h2>
      <ol className="terms__list terms__list--clauses" start={14}>
        <li>
          All personal information that you provide to us or which we obtain during the Activity
          shall be handled by us in accordance with these Terms &amp; Conditions and the PepsiCo
          privacy policy available at{' '}
          <a href={PRIVACY_URL} target="_blank" rel="noopener noreferrer">
            PepsiCo privacy policy
          </a>
        </li>
      </ol>

      <h2 className="terms__heading">General</h2>
      <ol className="terms__list terms__list--clauses" start={15}>
        <li>
          The Activity is subject to the laws of Pakistan and any disputes arising in connection
          with them shall be subject to the exclusive jurisdiction of the Pakistan courts.
        </li>
        <li>
          We reserve the right to hold void, suspend or cancel this Activity and/or change these
          Terms &amp; Conditions from time to time if we consider it necessary or appropriate to do
          so. It is your responsibility to review these Terms &amp; Conditions for any changes.
        </li>
        <li>
          For all enquiries in relation to the Activity or these Terms &amp; Conditions, please
          contact us at Pepsi Pakistan (
          <a
            href="https://www.instagram.com/pepsipakistan/"
            target="_blank"
            rel="noopener noreferrer"
          >
            @pepsipakistan
          </a>
          )
        </li>
      </ol>
    </section>
  )
}

export { PRIVACY_URL }