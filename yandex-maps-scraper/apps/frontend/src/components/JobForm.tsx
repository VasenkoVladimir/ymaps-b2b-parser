import { FormEvent, useState } from "react";

type Props = {
  onSubmit: (payload: Record<string, unknown>) => Promise<void>;
};

export function JobForm({ onSubmit }: Props) {
  const [form, setForm] = useState({
    keywords: "стоматология",
    categories: "стоматологии",
    region: "Свердловская область",
    city: "Екатеринбург",
    max_results: "20",
    max_scrolls: "20",
    open_each_card: false,
    save_raw_html: false,
    headless: false,
    interactive: true,
    delay_min_ms: "700",
    delay_max_ms: "1500",
  });

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    await onSubmit({
      keywords: form.keywords.split(",").map((item) => item.trim()).filter(Boolean),
      categories: form.categories.split(",").map((item) => item.trim()).filter(Boolean),
      region: form.region,
      city: form.city,
      max_results: form.max_results ? Number(form.max_results) : null,
      max_scrolls: Number(form.max_scrolls),
      open_each_card: form.open_each_card,
      save_raw_html: form.save_raw_html,
      headless: form.headless,
      interactive: form.interactive,
      delay_min_ms: Number(form.delay_min_ms),
      delay_max_ms: Number(form.delay_max_ms),
    });
  }

  return (
    <form className="form-grid" onSubmit={handleSubmit}>
      <label>
        Keywords
        <input value={form.keywords} onChange={(e) => setForm({ ...form, keywords: e.target.value })} />
      </label>
      <label>
        Categories
        <input value={form.categories} onChange={(e) => setForm({ ...form, categories: e.target.value })} />
      </label>
      <label>
        Region
        <input value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })} />
      </label>
      <label>
        City
        <input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
      </label>
      <label>
        Max results
        <input value={form.max_results} onChange={(e) => setForm({ ...form, max_results: e.target.value })} />
      </label>
      <label>
        Max scrolls
        <input value={form.max_scrolls} onChange={(e) => setForm({ ...form, max_scrolls: e.target.value })} />
      </label>
      <label>
        Delay min ms
        <input value={form.delay_min_ms} onChange={(e) => setForm({ ...form, delay_min_ms: e.target.value })} />
      </label>
      <label>
        Delay max ms
        <input value={form.delay_max_ms} onChange={(e) => setForm({ ...form, delay_max_ms: e.target.value })} />
      </label>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={form.open_each_card}
          onChange={(e) => setForm({ ...form, open_each_card: e.target.checked })}
        />
        Open each card
      </label>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={form.save_raw_html}
          onChange={(e) => setForm({ ...form, save_raw_html: e.target.checked })}
        />
        Save raw html
      </label>
      <label className="checkbox">
        <input type="checkbox" checked={form.headless} onChange={(e) => setForm({ ...form, headless: e.target.checked })} />
        Headless
      </label>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={form.interactive}
          onChange={(e) => setForm({ ...form, interactive: e.target.checked })}
        />
        Interactive mode
      </label>
      <button className="button" type="submit">
        Create Job
      </button>
    </form>
  );
}
