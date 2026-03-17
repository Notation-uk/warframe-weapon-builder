interface LoadingSpinnerProps {
  message?: string;
}

export default function LoadingSpinner({ message }: LoadingSpinnerProps) {
  return (
    <div className="flex flex-col items-center justify-center py-16">
      <div className="h-10 w-10 animate-spin rounded-full border-4 border-[#2a3548] border-t-[#00bfff]" />
      {message && (
        <p className="mt-4 text-sm text-[#8899aa]">{message}</p>
      )}
    </div>
  );
}
