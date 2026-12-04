import logging
import re
import threading
from email.mime.image import MIMEImage
from pathlib import Path

import requests
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import close_old_connections
from django.utils import timezone

from .truefan import assert_safe_video_url

logger = logging.getLogger("app")

UNSAFE_FILENAME = re.compile(r'[\\/:*?"<>|]+')
EMAIL_SENDING_MARKER = "sending"


def video_attachment_name(person_name: str) -> str:
    name = (person_name or "Fan").strip() or "Fan"
    name = UNSAFE_FILENAME.sub("", name).strip() or "Fan"
    return f"Pepsi x {name}.mp4"


def _load_mail_image():
    path = Path(settings.MAIL_IMAGE_PATH)
    if not path.is_file():
        raise FileNotFoundError(f"Mail image not found: {path}")
    data = path.read_bytes()
    suffix = path.suffix.lower()
    mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(suffix, "image/jpeg")
    return path.name, data, mime


def _download_video_bytes(video_url: str) -> bytes:
    assert_safe_video_url(video_url)
    max_bytes = min(settings.MAX_EMAIL_VIDEO_BYTES, settings.MAX_VIDEO_BYTES)
    # Long read timeout — ~18MB downloads need headroom.
    with requests.get(video_url, stream=True, timeout=(10, 180), allow_redirects=False) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"Video download HTTP {resp.status_code}")
        length = resp.headers.get("Content-Length")
        if length and length.isdigit() and int(length) > max_bytes:
            raise RuntimeError("Video too large to email")
        chunks = []
        total = 0
        for chunk in resp.iter_content(64 * 1024):
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                raise RuntimeError("Video too large to email")
            chunks.append(chunk)
    return b"".join(chunks)


def send_video_ready_email(job) -> bool:
    """
    Send HTML body image + MP4 attachment once. Returns True if SMTP accepted the message.
    Does not raise — failures are stored on the job.
    """
    if job.email_sent:
        return True
    if job.status != "success" or not job.video_url:
        return False

    user = job.user
    to_email = (user.email or "").strip()
    if not to_email:
        job.email_error = "Missing recipient email"
        job.save(update_fields=["email_error", "updated_at"])
        return False

    if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
        job.email_error = "EMAIL_HOST_USER / EMAIL_HOST_PASSWORD not configured"
        job.save(update_fields=["email_error", "updated_at"])
        logger.error("email skip order_id=%s: SMTP not configured", job.order_id)
        return False

    try:
        _image_name, image_bytes, image_mime = _load_mail_image()
        video_bytes = _download_video_bytes(job.video_url)
        filename = video_attachment_name(user.name)
        logger.info(
            "email upload start order_id=%s to=%s bytes=%s timeout=%s",
            job.order_id,
            to_email,
            len(video_bytes),
            settings.EMAIL_TIMEOUT,
        )

        terms_url = getattr(
            settings, "TERMS_URL", "https://rapmynamepepsi.com/#terms"
        )
        text_body = (
            f"Hi {user.name},\n\n"
            "Your Pepsi x Young Stunners drop is ready.\n"
            "Your personalized video is attached.\n\n"
            "Enjoy the drop.\n\n"
            "*This is an automated email. Please do not reply to this message*\n"
            f"T&Cs apply: {terms_url}\n"
        )
        html_body = (
            f"<p>Hi {user.name},</p>"
            "<p>Your Pepsi x Young Stunners drop is ready.</p>"
            '<p><img src="cid:mail_image" alt="Pepsi x Young Stunners" '
            'style="max-width:100%;height:auto;display:block;"/></p>'
            "<p>Your personalized video is attached.</p>"
            "<p>Enjoy the drop.</p>"
            "<p><em>*This is an automated email. Please do not reply to this message*</em></p>"
            f'<p><a href="{terms_url}">T&amp;Cs</a> apply</p>'
        )

        msg = EmailMultiAlternatives(
            subject="Pepsi x Young Stunners",
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
        )
        msg.attach_alternative(html_body, "text/html")

        subtype = (image_mime.split("/")[-1] or "jpeg").lower()
        if subtype == "jpg":
            subtype = "jpeg"
        image = MIMEImage(image_bytes, _subtype=subtype)
        image.add_header("Content-ID", "<mail_image>")
        image.add_header("Content-Disposition", "inline", filename="mail_image.jpeg")
        msg.attach(image)

        msg.attach(filename, video_bytes, "video/mp4")
        msg.send(fail_silently=False)

        job.email_sent = True
        job.email_sent_at = timezone.now()
        job.email_error = ""
        job.save(update_fields=["email_sent", "email_sent_at", "email_error", "updated_at"])
        logger.info("email sent order_id=%s to=%s file=%s", job.order_id, to_email, filename)
        return True
    except Exception as exc:
        err = str(exc)[:300]
        job.email_error = err
        job.save(update_fields=["email_error", "updated_at"])
        logger.exception("email failed order_id=%s to=%s", job.order_id, to_email)
        return False


def _send_video_ready_email_by_id(job_id: int) -> None:
    close_old_connections()
    try:
        from .models import VideoJob

        job = VideoJob.objects.select_related("user").filter(pk=job_id).first()
        if not job:
            return
        send_video_ready_email(job)
    finally:
        close_old_connections()


def queue_video_ready_email(job) -> bool:
    """
    Claim the job for sending and run SMTP in a background thread so status polls stay fast.
    Returns True if a send was queued (or already sent).
    """
    from .models import VideoJob

    if job.email_sent:
        return True
    if job.status != "success" or not job.video_url:
        return False

    # Claim exactly once — skip if already sent or another worker marked "sending".
    claimed = (
        VideoJob.objects.filter(pk=job.pk, email_sent=False)
        .exclude(email_error=EMAIL_SENDING_MARKER)
        .update(email_error=EMAIL_SENDING_MARKER, updated_at=timezone.now())
    )
    if not claimed:
        return False

    job.email_error = EMAIL_SENDING_MARKER
    thread = threading.Thread(
        target=_send_video_ready_email_by_id,
        args=(job.pk,),
        name=f"email-job-{job.pk}",
        daemon=True,
    )
    thread.start()
    logger.info("email queued order_id=%s", job.order_id)
    return True
