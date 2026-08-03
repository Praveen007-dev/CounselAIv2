type Props = {
  message: string;
};

function ErrorCard({ message }: Props) {
  return (
    <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 shadow-sm">
      {message}
    </div>
  );
}

export default ErrorCard;
