type Props = {
  title: string;
  message: string;
  onConfirm: () => void;
  onCancel: () => void;
};

function ConfirmationDialog({ title, message, onConfirm, onCancel }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
      <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-xl">
        <h3 className="text-lg font-semibold text-slate-900">{title}</h3>
        <p className="mt-3 text-sm leading-6 text-slate-600">{message}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" onClick={onCancel} className="rounded-full border border-slate-200 px-4 py-2 text-sm text-slate-700">
            Cancel
          </button>
          <button type="button" onClick={onConfirm} className="rounded-full bg-[#0B1F3A] px-4 py-2 text-sm text-white">
            Confirm
          </button>
        </div>
      </div>
    </div>
  );
}

export default ConfirmationDialog;
