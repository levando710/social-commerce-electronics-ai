import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { api } from '../api/client.js';
import { MISMATCH_ERROR, PASSWORD_ERROR, fieldErrors, isStrongPassword, passwordRules } from '../components/auth/password.js';
import Alert from '../components/ui/Alert.jsx';
import Button from '../components/ui/Button.jsx';
import Checkbox from '../components/ui/Checkbox.jsx';
import Icon from '../components/ui/Icon.jsx';
import OtpInput from '../components/ui/OtpInput.jsx';
import PasswordRules from '../components/ui/PasswordRules.jsx';
import TextField from '../components/ui/TextField.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { clock, useCountdown } from '../hooks/useCountdown.js';
import { dateOnly, maskEmail } from '../utils.js';
import './Auth.css';

const MAILPIT = 'http://localhost:8025';
const RESEND_SECONDS = 60; // app.otp.resend-interval; the resend answer overrides it with retryAfter
const OTP_MINUTES = 5; // app.otp.ttl
const LOOKS_LIKE_EMAIL = /^[^\s@]+@[^\s@]+$/;
const OTP_ERRORS = ['OTP_INVALID', 'OTP_EXPIRED', 'OTP_TOO_MANY_ATTEMPTS'];

const after = (seconds) => (seconds ? Date.now() + seconds * 1000 : 0);

/** Development help only: where the OTP mails end up, and the seed accounts. */
function DevHint({ accounts = false }) {
  if (!import.meta.env.DEV) return null;
  return (
    <Alert tone="info" className="ui-auth-form__dev">
      {accounts ? (
        <>Admin seed: admin@techmarket.local / Admin@12345<br />Dữ liệu perf: perf1@perf.local / Password1</>
      ) : (
        <>Môi trường dev: mã OTP được gửi tới Mailpit — mở <a href={MAILPIT} target="_blank" rel="noreferrer">{MAILPIT}</a>.</>
      )}
    </Alert>
  );
}

function Heading({ icon, title, children }) {
  return (
    <>
      {icon && <span className="ui-auth-form__icon"><Icon name={icon} size="lg" /></span>}
      <h1 className="ui-auth-form__title">{title}</h1>
      {children && <p className="ui-auth-form__lead">{children}</p>}
    </>
  );
}

const BackLink = ({ to, children }) => (
  <div className="ui-auth-form__back"><Link to={to} className="ui-auth-form__link">← {children}</Link></div>
);

/** AUTH-03. Returns the cooldown in seconds, or 0 when the request failed. */
function useResend() {
  const toast = useToast();
  return async (email, purpose) => {
    try {
      const r = await api.post('/auth/resend-otp', { email, purpose });
      toast.push(`${r.message}. Có thể gửi lại sau ${r.retryAfter}s`);
      return r.retryAfter;
    } catch (e) {
      toast.error(e);
      return 0;
    }
  };
}

export function Login() {
  const { acceptTokens } = useAuth();
  const toast = useToast();
  const resend = useResend();
  const navigate = useNavigate();
  const loc = useLocation();
  const [form, setForm] = useState({ email: '', password: '' });
  const [busy, setBusy] = useState(false);
  // The last refusal of AUTH-04 that has its own state on screen: { code, until, lockedUntil, reason }.
  const [problem, setProblem] = useState(null);
  const lockedFor = useCountdown(problem?.until);
  const code = problem?.code === 'LOGIN_TEMPORARILY_LOCKED' && !lockedFor ? undefined : problem?.code;
  const blocked = code === 'LOGIN_TEMPORARILY_LOCKED' || code === 'ACCOUNT_LOCKED';

  const set = (patch) => {
    setForm((f) => ({ ...f, ...patch }));
    // The lock states belong to the account: only another email clears them.
    if ('email' in patch || !blocked) setProblem(null);
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const data = await api.post('/auth/login', form);
      await acceptTokens(data);
      toast.push(`Xin chào ${data.user.fullName}`);
      navigate(loc.state?.from || '/', { replace: true });
    } catch (err) {
      if (['INVALID_CREDENTIALS', 'ACCOUNT_NOT_VERIFIED'].includes(err.code)) {
        setProblem({ code: err.code });
      } else if (err.code === 'LOGIN_TEMPORARILY_LOCKED') {
        setProblem({ code: err.code, until: after(err.extra.retryAfter || 1) });
      } else if (err.code === 'ACCOUNT_LOCKED') {
        setProblem({ code: err.code, lockedUntil: err.extra.lockedUntil, reason: err.extra.reason });
      } else {
        toast.error(err);
      }
    } finally {
      setBusy(false);
    }
  };

  const verifyNow = async () => {
    const cooldown = await resend(form.email, 'VERIFY_EMAIL');
    navigate('/verify', { state: { email: form.email, resendAt: after(cooldown || RESEND_SECONDS) } });
  };

  return (
    <>
      <Heading title="Đăng nhập">
        Chào mừng trở lại! Đăng nhập để theo dõi bảng tin, nhắn tin với người bán và đăng bài.
      </Heading>
      {code === 'LOGIN_TEMPORARILY_LOCKED' && (
        // TODO(backend): the design says "nhập sai 5 lần"; the answer carries no count.
        <Alert tone="danger" icon="lock" title="Tạm khóa đăng nhập" className="ui-auth-form__block">
          Bạn đã nhập sai quá số lần cho phép. Thử lại sau {clock(lockedFor)}.
        </Alert>
      )}
      {code === 'ACCOUNT_LOCKED' && (
        <Alert tone="danger" icon="ban" title="Tài khoản đang bị khóa" className="ui-auth-form__block">
          {problem.lockedUntil ? `Khóa đến ${dateOnly(problem.lockedUntil)}.` : 'Khóa vô thời hạn.'}
          {problem.reason && ` Lý do: ${problem.reason}.`}
        </Alert>
      )}
      {code === 'ACCOUNT_NOT_VERIFIED' && (
        <>
          <Alert tone="warning" icon="mail" title="Email chưa được xác thực" className="ui-auth-form__block">
            Kiểm tra hộp thư để nhập mã OTP và kích hoạt tài khoản.
          </Alert>
          <Button variant="secondary" icon="send" block className="ui-auth-form__block" onClick={verifyNow}>
            Gửi lại mã xác thực
          </Button>
        </>
      )}
      <form onSubmit={submit}>
        <TextField
          label="Email" icon="mail" type="email" required autoComplete="username" placeholder="email@vidu.com"
          value={form.email} onChange={(e) => set({ email: e.target.value })}
        />
        <TextField
          label="Mật khẩu" icon="lock" type="password" required autoComplete="current-password" placeholder="Nhập mật khẩu"
          // TODO(backend): the design adds "Còn n lần thử"; the answer carries no count.
          error={code === 'INVALID_CREDENTIALS' ? 'Email hoặc mật khẩu không đúng.' : undefined}
          value={form.password} onChange={(e) => set({ password: e.target.value })}
        />
        {/* TODO(backend): "Ghi nhớ đăng nhập" has no login parameter, so it is hidden. */}
        <div className="ui-auth-form__row">
          <span />
          <Link to="/forgot-password" className="ui-auth-form__link">Quên mật khẩu?</Link>
        </div>
        <Button type="submit" block disabled={busy || blocked}>{busy ? 'Đang đăng nhập…' : 'Đăng nhập'}</Button>
      </form>
      <div className="ui-auth-form__divider">hoặc</div>
      <Button as={Link} to="/" variant="secondary" icon="eye" block>Xem bảng tin với tư cách khách</Button>
      <DevHint accounts />
    </>
  );
}

export function Register() {
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ fullName: '', email: '', password: '', confirm: '' });
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [errors, setErrors] = useState({});
  const [touched, setTouched] = useState({});
  const set = (key) => (e) => {
    setForm((f) => ({ ...f, [key]: e.target.value }));
    setErrors((old) => ({ ...old, [key]: undefined }));
  };
  const touch = (key) => () => setTouched((t) => ({ ...t, [key]: true }));

  const weak = !isStrongPassword(form.password);
  const mismatch = form.confirm !== form.password;
  const valid = form.fullName.trim() && LOOKS_LIKE_EMAIL.test(form.email) && !weak && !mismatch && agreed;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const { fullName, email, password } = form;
      const r = await api.post('/auth/register', { fullName, email, password });
      toast.push(`Đã gửi mã xác thực tới ${r.email} (hiệu lực ${r.otpExpiresIn / 60} phút)`);
      navigate('/verify', {
        state: { email: r.email, ttl: r.otpExpiresIn, expiresAt: after(r.otpExpiresIn), resendAt: after(RESEND_SECONDS) },
      });
    } catch (err) {
      if (err.code === 'EMAIL_EXISTS') {
        setErrors({ email: 'Email này đã được đăng ký. Hãy đăng nhập hoặc dùng email khác.' });
      } else if (err.code === 'VALIDATION_ERROR' && err.details.length) {
        setErrors(fieldErrors(err));
      } else {
        toast.error(err);
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Heading title="Tạo tài khoản">Chỉ mất 1 phút. Chúng tôi sẽ gửi mã OTP 6 số về email để xác thực.</Heading>
      <form onSubmit={submit}>
        <TextField
          label="Họ và tên" icon="user" required maxLength={100} autoComplete="name" placeholder="Nguyễn Văn A"
          value={form.fullName} onChange={set('fullName')} error={errors.fullName}
        />
        <TextField
          label="Email" icon="mail" type="email" required autoComplete="email" placeholder="email@vidu.com"
          value={form.email} onChange={set('email')} error={errors.email}
        />
        <TextField
          label="Mật khẩu" icon="lock" type="password" required maxLength={72} autoComplete="new-password"
          placeholder="Tạo mật khẩu" value={form.password} onChange={set('password')} onBlur={touch('password')}
          error={errors.password || (touched.password && form.password && weak ? PASSWORD_ERROR : undefined)}
        />
        {form.password && <PasswordRules rules={passwordRules(form.password)} className="ui-auth-form__block" />}
        <TextField
          label="Nhập lại mật khẩu" icon="lock" type="password" required maxLength={72} autoComplete="new-password"
          placeholder="Nhập lại mật khẩu" value={form.confirm} onChange={set('confirm')} onBlur={touch('confirm')}
          error={form.confirm && mismatch && (touched.confirm || form.confirm.length >= form.password.length)
            ? MISMATCH_ERROR : undefined}
        />
        {/* TODO(backend): there are no terms pages and nothing is stored; the box only gates the button. */}
        <Checkbox className="ui-auth-form__block" checked={agreed} onChange={(e) => setAgreed(e.target.checked)}>
          Tôi đồng ý với Điều khoản &amp; Quy tắc cộng đồng
        </Checkbox>
        <Button type="submit" block disabled={busy || !valid}>Tạo tài khoản</Button>
      </form>
    </>
  );
}

export function VerifyEmail() {
  const { acceptTokens } = useAuth();
  const toast = useToast();
  const resend = useResend();
  const navigate = useNavigate();
  const loc = useLocation();
  const known = loc.state?.email || '';
  const [email, setEmail] = useState(known);
  const [otp, setOtp] = useState('');
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState(null); // one of OTP_ERRORS
  const [expiresAt, setExpiresAt] = useState(loc.state?.expiresAt || 0);
  const [resendAt, setResendAt] = useState(loc.state?.resendAt || 0);
  const expiresIn = useCountdown(expiresAt);
  const cooldown = useCountdown(resendAt);
  const dead = problem === 'OTP_EXPIRED' || problem === 'OTP_TOO_MANY_ATTEMPTS';

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const data = await api.post('/auth/verify-email', { email, otp });
      await acceptTokens(data);
      toast.push('Xác thực thành công, chào mừng bạn!');
      navigate('/');
    } catch (err) {
      if (OTP_ERRORS.includes(err.code)) {
        setProblem(err.code);
      } else {
        toast.error(err);
        if (err.code === 'ALREADY_VERIFIED') navigate('/login');
      }
    } finally {
      setBusy(false);
    }
  };

  const sendAgain = async () => {
    const seconds = await resend(email, 'VERIFY_EMAIL');
    if (!seconds) return;
    setResendAt(after(seconds));
    setExpiresAt(after(loc.state?.ttl || OTP_MINUTES * 60));
    setProblem(null);
    setOtp('');
  };

  const emailField = !known && (
    <TextField label="Email" icon="mail" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
  );

  return (
    <>
      <Heading icon="mail" title="Xác thực email">
        {known
          ? `Nhập mã 6 số vừa gửi tới ${maskEmail(known)}. Mã có hiệu lực trong ${OTP_MINUTES} phút.`
          : `Nhập email đã đăng ký và mã 6 số. Mã có hiệu lực trong ${OTP_MINUTES} phút.`}
      </Heading>
      {dead ? (
        <>
          {emailField}
          <Alert tone="warning" icon="clock" title="Mã đã hết hiệu lực" className="ui-auth-form__block">
            Mã quá {OTP_MINUTES} phút hoặc đã nhập sai quá số lần. Vui lòng yêu cầu mã mới.
          </Alert>
          <Button icon="send" block disabled={cooldown > 0 || !email} onClick={sendAgain}>Gửi mã mới</Button>
          <p className="ui-auth-form__note">
            {cooldown > 0 ? `Có thể gửi lại sau ${cooldown} giây` : `Mỗi lần gửi cách nhau ${RESEND_SECONDS} giây`}
          </p>
        </>
      ) : (
        <form onSubmit={submit}>
          {emailField}
          <OtpInput
            value={otp} autoFocus={!!known} error={problem === 'OTP_INVALID'}
            onChange={(v) => { setOtp(v); setProblem(null); }}
          />
          {problem === 'OTP_INVALID' && (
            // TODO(backend): the design adds "Bạn còn n lần thử"; the answer carries no count.
            <Alert tone="danger" title="Mã xác thực không đúng" className="ui-auth-form__error">
              Kiểm tra lại mã trong email mới nhất.
            </Alert>
          )}
          <div className="ui-auth-form__timer">
            {expiresAt > 0 && (
              <span className="ui-auth-form__expiry">
                <Icon name="clock" size="sm" />Mã hết hạn sau <strong>{clock(expiresIn)}</strong>
              </span>
            )}
            <span className="ui-auth-form__cooldown">
              {cooldown > 0 ? `Gửi lại mã sau ${cooldown}s` : (
                <Button variant="ghost" size="sm" className="ui-auth-form__text-btn" disabled={!email} onClick={sendAgain}>
                  Gửi lại mã
                </Button>
              )}
            </span>
          </div>
          <Button type="submit" block disabled={busy || otp.length !== 6 || !email}>Xác thực &amp; kích hoạt</Button>
        </form>
      )}
      <BackLink to="/register">Đổi email đăng ký</BackLink>
      <DevHint />
    </>
  );
}

export function ForgotPassword() {
  const toast = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const r = await api.post('/auth/forgot-password', { email });
      toast.push(r.message);
      navigate('/reset-password', { state: { email, resendAt: after(RESEND_SECONDS) } });
    } catch (err) {
      toast.error(err);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <Heading icon="lock" title="Quên mật khẩu?">
        Nhập email đã đăng ký. Chúng tôi sẽ gửi mã OTP 6 số để bạn đặt lại mật khẩu.
      </Heading>
      <form onSubmit={submit}>
        <TextField
          label="Email" icon="mail" type="email" required autoComplete="email" placeholder="email@vidu.com"
          value={email} onChange={(e) => setEmail(e.target.value)}
        />
        <Button type="submit" icon="send" block disabled={busy}>Gửi mã xác nhận</Button>
      </form>
      <BackLink to="/login">Quay lại đăng nhập</BackLink>
      <DevHint />
    </>
  );
}

export function ResetPassword() {
  const toast = useToast();
  const resend = useResend();
  const navigate = useNavigate();
  const loc = useLocation();
  const known = loc.state?.email || '';
  const [form, setForm] = useState({ email: known, otp: '', newPassword: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [resendAt, setResendAt] = useState(loc.state?.resendAt || 0);
  const cooldown = useCountdown(resendAt);
  const update = (key, value) => {
    setForm((f) => ({ ...f, [key]: value }));
    setErrors((old) => ({ ...old, [key]: undefined }));
  };
  const set = (key) => (e) => update(key, e.target.value);
  const weak = !isStrongPassword(form.newPassword);
  const mismatch = form.confirm !== form.newPassword;
  const valid = LOOKS_LIKE_EMAIL.test(form.email) && form.otp.length === 6 && !weak && !mismatch;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const { email, otp, newPassword } = form;
      const r = await api.post('/auth/reset-password', { email, otp, newPassword });
      toast.push(r.message);
      navigate('/login');
    } catch (err) {
      if (err.code === 'OTP_TOO_MANY_ATTEMPTS') setErrors({ otp: err.message });
      else if (OTP_ERRORS.includes(err.code)) setErrors({ otp: 'Mã không đúng hoặc đã hết hạn.' });
      else if (err.code === 'VALIDATION_ERROR' && err.details.length) setErrors(fieldErrors(err));
      else toast.error(err);
    } finally {
      setBusy(false);
    }
  };

  const sendAgain = async () => {
    const seconds = await resend(form.email, 'RESET_PASSWORD');
    if (!seconds) return;
    setResendAt(after(seconds));
    setForm((f) => ({ ...f, otp: '' }));
    setErrors({});
  };
  const resendProps = { disabled: cooldown > 0 || !form.email, onClick: sendAgain };
  const resendLabel = cooldown > 0 ? `Gửi lại mã sau ${cooldown}s` : 'Gửi lại mã';

  return (
    <>
      <Heading icon="refresh" title="Đặt mật khẩu mới">
        {known
          ? `Mã đã gửi tới ${maskEmail(known)} (hiệu lực ${OTP_MINUTES} phút).`
          : `Nhập email và mã OTP đã nhận (hiệu lực ${OTP_MINUTES} phút).`}
      </Heading>
      <form onSubmit={submit}>
        {!known && (
          <TextField
            label="Email" icon="mail" type="email" required value={form.email} onChange={set('email')} error={errors.email}
          />
        )}
        <TextField
          label="Mã OTP" icon="mail" required inputMode="numeric" autoComplete="one-time-code" placeholder="6 chữ số"
          value={form.otp} error={errors.otp} onChange={(e) => update('otp', e.target.value.replace(/\D/g, '').slice(0, 6))}
        />
        {errors.otp && (
          <Button variant="secondary" icon="send" block className="ui-auth-form__block" {...resendProps}>{resendLabel}</Button>
        )}
        <TextField
          label="Mật khẩu mới" icon="lock" type="password" required maxLength={72} autoComplete="new-password"
          value={form.newPassword} onChange={set('newPassword')} error={errors.newPassword}
        />
        {form.newPassword && weak && (
          <PasswordRules rules={passwordRules(form.newPassword)} className="ui-auth-form__block" />
        )}
        <TextField
          label="Nhập lại mật khẩu mới" icon="lock" type="password" required maxLength={72} autoComplete="new-password"
          value={form.confirm} onChange={set('confirm')}
          error={form.confirm && mismatch && form.confirm.length >= form.newPassword.length ? MISMATCH_ERROR : undefined}
        />
        <Button type="submit" block disabled={busy || !valid}>Đặt lại mật khẩu</Button>
      </form>
      <div className="ui-auth-form__row ui-auth-form__back">
        <Link to="/login" className="ui-auth-form__link">← Quay lại đăng nhập</Link>
        {/* TODO(design): resending is only drawn in the error state; it stays reachable here. */}
        {!errors.otp && (
          <Button variant="ghost" size="sm" className="ui-auth-form__text-btn" {...resendProps}>{resendLabel}</Button>
        )}
      </div>
      <DevHint />
    </>
  );
}
