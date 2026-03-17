interface ErrorMessageProps {
  message: string;
  onRetry?: () => void;
}

export default function ErrorMessage({ message, onRetry }: ErrorMessageProps) {
  return (
    <div className="rounded border border-[#ff4757]/30 bg-[#ff4757]/10 px-4 py-3">
      <p className="text-sm text-[#ff4757]">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-2 rounded bg-[#ff4757]/20 px-3 py-1 text-xs font-medium text-[#ff4757] transition-colors hover:bg-[#ff4757]/30"
        >
          Retry
        </button>
      )}
    </div>
  );
}
