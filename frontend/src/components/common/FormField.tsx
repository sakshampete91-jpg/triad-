import React from 'react';

interface FormFieldProps {
  id: string;
  label: string;
  required?: boolean;
  errorMessage?: string;
  children: (inputProps: {
    id: string;
    'aria-invalid': boolean;
    'aria-describedby': string | undefined;
  }) => React.ReactNode;
}

/** Accessible labeled form field wrapper linking validation alerts via ARIA attributes. */
export const FormField: React.FC<FormFieldProps> = ({
  id,
  label,
  required = false,
  errorMessage,
  children,
}) => {
  const errorId = `${id}_err`;
  const hasError = Boolean(errorMessage);

  return (
    <div>
      <label
        htmlFor={id}
        className={`mb-1 block text-xs ${required ? 'font-semibold' : 'font-medium'} text-[#182235]`}
      >
        {label}{' '}
        {required && (
          <span className="text-red-700" aria-hidden="true">
            *
          </span>
        )}
      </label>
      {children({
        id,
        'aria-invalid': hasError,
        'aria-describedby': hasError ? errorId : undefined,
      })}
      {errorMessage && (
        <p id={errorId} role="alert" className="mt-1 text-xs text-red-700">
          {errorMessage}
        </p>
      )}
    </div>
  );
};
