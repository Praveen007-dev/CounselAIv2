import { UploadCloud } from 'lucide-react';

type Props = {
  onFileSelect: (file: File) => void;
  isUploading?: boolean;
};

function UploadWidget({ onFileSelect, isUploading }: Props) {
  return (
    <label className="flex cursor-pointer flex-col items-center justify-center rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-10 text-center shadow-sm transition hover:border-[#0B1F3A] hover:bg-slate-100">
      <UploadCloud size={32} className="text-[#0B1F3A]" />
      <input type="file" className="hidden" onChange={(event) => event.target.files?.[0] && onFileSelect(event.target.files[0])} />
      <p className="mt-4 font-semibold text-slate-900">Drag and drop your legal document here</p>
      <p className="mt-2 text-sm text-slate-600">PDF, DOCX, or TXT up to 10 MB</p>
      {isUploading ? <p className="mt-4 text-sm text-[#D4AF37]">Uploading...</p> : null}
    </label>
  );
}

export default UploadWidget;
