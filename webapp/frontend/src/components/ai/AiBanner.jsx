import { Link } from 'react-router-dom';
import Button from '../ui/Button.jsx';
import Icon from '../ui/Icon.jsx';
import './AiBanner.css';

export const assistantUrl = (question) => (question ? `/assistant?q=${encodeURIComponent(question)}` : '/assistant');

/** Invitation to the assistant above the marketplace results; `question` is filled into its input. */
export default function AiBanner({ question }) {
  return (
    <section className="ui-ai-banner">
      <span className="ui-ai-banner__icon"><Icon name="sparkles" size="md" /></span>
      <div className="ui-ai-banner__text">
        <p className="ui-ai-banner__title">Chưa biết chọn máy nào? Hỏi AI so sánh giúp bạn</p>
        <p className="ui-ai-banner__sub">Trả lời dựa trên các bài đang bán, kèm link bài nguồn</p>
      </div>
      <Button as={Link} to={assistantUrl(question)} variant="ai" size="sm" icon="sparkles">Hỏi AI</Button>
    </section>
  );
}
