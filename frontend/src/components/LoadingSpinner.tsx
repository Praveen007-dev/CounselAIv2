function LoadingSpinner() {
  return (
    <div className="flex items-center gap-3 text-sm text-slate-600">
      <span className="h-3 w-3 animate-pulse rounded-full bg-[#D4AF37]" />
      <span>Loading legal insights...</span>
    </div>
  );
}

export default LoadingSpinner;
