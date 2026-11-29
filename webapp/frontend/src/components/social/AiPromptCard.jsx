import { Link } from 'react-router-dom';
import Button from '../ui/Button.jsx';
import Icon from '../ui/Icon.jsx';
import './AiPromptCard.css';

/** Invitation to the shopping assistant (right rail). */
export default function AiPromptCard({ title = 'Hỏi AI tư vấn mua máy', text = 'Trả lời kèm bài đăng thật' }) {
  return (
    <section className="ui-ai-prompt">
      <div className="ui-ai-prompt__top">
        <span className="ui-ai-prompt__icon"><Icon name="sparkles" size="md" /></span>
        <div>
          <div className="ui-ai-prompt__title">{title}</div>
          <div className="ui-ai-prompt__text">{text}</div>
        </div>
      </div>
      <Button as={Link} to="/assistant" variant="ai" size="sm" icon="sparkles" block>Hỏi AI ngay</Button>
    </section>
  );
}
