interface BadgeProps {
  label: string;
  variant?: 'default' | 'accent' | 'gold' | 'danger';
}

const VARIANT_CLASSES: Record<NonNullable<BadgeProps['variant']>, string> = {
  default: 'bg-[#2a3548] text-[#8899aa]',
  accent: 'bg-[#00bfff]/15 text-[#00bfff]',
  gold: 'bg-[#d4a843]/15 text-[#d4a843]',
  danger: 'bg-[#ff4757]/15 text-[#ff4757]',
};

export default function Badge({ label, variant = 'default' }: BadgeProps) {
  return (
    <span
      className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${VARIANT_CLASSES[variant]}`}
    >
      {label}
    </span>
  );
}
