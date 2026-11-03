import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { api } from '../api/client.js';
import { Field } from '../components/common.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';

const MAILPIT = 'http://localhost:8025';

function MailHint() {
  return (
    <p className="muted">
      Môi trường dev: mã OTP được gửi tới Mailpit — mở <a href={MAILPIT} target="_blank" rel="noreferrer">{MAILPIT}</a>.
    </p>
  );
}

function ResendButton({ email, purpose }) {
  const toast = useToast();
  return (
    <button type="button" className="ghost small" onClick={async () => {
      try {
        const r = await api.post('/auth/resend-otp', { email, purpose });
        toast.push(`${r.message}. Có thể gửi lại sau ${r.retryAfter}s`);
      } catch (e) {
        toast.error(e);
      }
    }}>Gửi lại mã</button>
  );
}

export function Login() {
  const { acceptTokens } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const loc = useLocation();
  const [form, setForm] = useState({ email: '', password: '' });
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const data = await api.post('/auth/login', form);
      await acceptTokens(data);
      toast.push(`Xin chào ${data.user.fullName}`);
      navigate(loc.state?.from || '/', { replace: true });
    } catch (err) {
      toast.error(err);
      if (err.code === 'ACCOUNT_NOT_VERIFIED') navigate('/verify', { state: { email: form.email } });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="narrow card">
      <h1>Đăng nhập</h1>
      <form onSubmit={submit}>
        <Field label="Email">
          <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        </Field>
        <Field label="Mật khẩu">
          <input type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </Field>
        <button className="full" disabled={busy}>{busy ? 'Đang đăng nhập…' : 'Đăng nhập'}</button>
      </form>
      <hr />
      <div className="row between small">
        <Link to="/register">Tạo tài khoản</Link>
        <Link to="/forgot-password">Quên mật khẩu?</Link>
      </div>
      <p className="muted" style={{ marginTop: 12 }}>
        Admin seed: <span className="mono">admin@techmarket.local / Admin@12345</span><br />
        Dữ liệu perf: <span className="mono">perf1@perf.local / Password1</span>
      </p>
    </div>
  );
}

export function Register() {
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ fullName: '', email: '', password: '' });
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const r = await api.post('/auth/register', form);
      toast.push(`Đã gửi mã xác thực tới ${r.email} (hiệu lực ${r.otpExpiresIn / 60} phút)`);
      navigate('/verify', { state: { email: r.email } });
    } catch (err) {
      toast.error(err);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="narrow card">
      <h1>Đăng ký</h1>
      <form onSubmit={submit}>
        <Field label="Họ tên">
          <input required maxLength={100} value={form.fullName} onChange={(e) => setForm({ ...form, fullName: e.target.value })} />
        </Field>
        <Field label="Email">
          <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        </Field>
        <Field label="Mật khẩu">
          <input type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <div className="muted">8–72 ký tự, có chữ hoa, chữ thường và chữ số</div>
        </Field>
        <button className="full" disabled={busy}>Đăng ký</button>
      </form>
      <hr />
      <Link className="small" to="/login">Đã có tài khoản? Đăng nhập</Link>
    </div>
  );
}

export function VerifyEmail() {
  const { acceptTokens } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const loc = useLocation();
  const [email, setEmail] = useState(loc.state?.email || '');
  const [otp, setOtp] = useState('');
  const submit = async (e) => {
    e.preventDefault();
    try {
      const data = await api.post('/auth/verify-email', { email, otp });
      await acceptTokens(data);
      toast.push('Xác thực thành công, chào mừng bạn!');
      navigate('/');
    } catch (err) {
      toast.error(err);
    }
  };
  return (
    <div className="narrow card">
      <h1>Xác thực email</h1>
      <MailHint />
      <form onSubmit={submit}>
        <Field label="Email">
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Mã OTP (6 chữ số)">
          <input required pattern="\d{6}" maxLength={6} value={otp} onChange={(e) => setOtp(e.target.value)} />
        </Field>
        <div className="row">
          <button>Xác thực</button>
          <ResendButton email={email} purpose="VERIFY_EMAIL" />
        </div>
      </form>
    </div>
  );
}

export function ForgotPassword() {
  const toast = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const submit = async (e) => {
    e.preventDefault();
    try {
      const r = await api.post('/auth/forgot-password', { email });
      toast.push(r.message);
      navigate('/reset-password', { state: { email } });
    } catch (err) {
      toast.error(err);
    }
  };
  return (
    <div className="narrow card">
      <h1>Quên mật khẩu</h1>
      <MailHint />
      <form onSubmit={submit}>
        <Field label="Email">
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <button className="full">Gửi mã</button>
      </form>
    </div>
  );
}

export function ResetPassword() {
  const toast = useToast();
  const navigate = useNavigate();
  const loc = useLocation();
  const [form, setForm] = useState({ email: loc.state?.email || '', otp: '', newPassword: '' });
  const submit = async (e) => {
    e.preventDefault();
    try {
      const r = await api.post('/auth/reset-password', form);
      toast.push(r.message);
      navigate('/login');
    } catch (err) {
      toast.error(err);
    }
  };
  return (
    <div className="narrow card">
      <h1>Đặt lại mật khẩu</h1>
      <MailHint />
      <form onSubmit={submit}>
        <Field label="Email">
          <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        </Field>
        <Field label="Mã OTP">
          <input required maxLength={6} value={form.otp} onChange={(e) => setForm({ ...form, otp: e.target.value })} />
        </Field>
        <Field label="Mật khẩu mới">
          <input type="password" required value={form.newPassword} onChange={(e) => setForm({ ...form, newPassword: e.target.value })} />
        </Field>
        <div className="row">
          <button>Đặt lại</button>
          <ResendButton email={form.email} purpose="RESET_PASSWORD" />
        </div>
      </form>
    </div>
  );
}
