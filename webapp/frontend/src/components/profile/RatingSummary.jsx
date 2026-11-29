import RatingStars from './RatingStars.jsx';

/** Average, stars, count and one bar per star level. summary: { avg, count, distribution }. */
export default function RatingSummary({ summary }) {
  const { avg, count, distribution } = summary;
  return (
    <div className="ui-rating-summary">
      <div className="ui-rating-summary__top">
        <span className="ui-rating-summary__score">{Number(avg || 0).toFixed(1)}</span>
        <div>
          <RatingStars value={avg} />
          <div className="ui-note">{count} lượt đánh giá</div>
        </div>
      </div>
      {['5', '4', '3', '2', '1'].map((level) => (
        <div key={level} className="ui-rating-summary__row">
          <span>{level}★</span>
          <span className="ui-rating-summary__track">
            <span style={{ width: count ? `${((distribution?.[level] || 0) / count) * 100}%` : 0 }} />
          </span>
          <span>{distribution?.[level] || 0}</span>
        </div>
      ))}
    </div>
  );
}
