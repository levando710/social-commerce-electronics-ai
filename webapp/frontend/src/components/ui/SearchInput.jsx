import { forwardRef } from 'react';
import Icon from './Icon.jsx';
import './SearchInput.css';

/** Pill search box. size: md (40) | sm (38). Wrap it in a <form> to submit on Enter. */
const SearchInput = forwardRef(function SearchInput(
  { size = 'md', className = '', placeholder, 'aria-label': ariaLabel, ...props },
  ref,
) {
  return (
    <span className={`ui-search ui-search--${size} ${className}`.trim()}>
      <Icon name="search" size="sm" />
      <input
        ref={ref} type="search" className="ui-search__input" placeholder={placeholder}
        aria-label={ariaLabel || placeholder} {...props}
      />
    </span>
  );
});

export default SearchInput;
