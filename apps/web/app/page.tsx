"use client";

import { ApiError, boxPercent, read, reason, type Client, type Wire } from "@shelfpilot/client";
import { authenticatedClient, useSession } from "@shelfpilot/client/session";
import { createClient } from "@supabase/supabase-js";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";

const provider = process.env.NEXT_PUBLIC_SUPABASE_URL;
const publishableKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
const supabase = provider && publishableKey ? createClient(provider, publishableKey, {
  auth: {
    storage: {
      getItem: (key) => typeof window === "undefined" ? null : sessionStorage.getItem(key),
      setItem: (key, value) => { if (typeof window !== "undefined") sessionStorage.setItem(key, value); },
      removeItem: (key) => { if (typeof window !== "undefined") sessionStorage.removeItem(key); },
    },
    detectSessionInUrl: false,
  },
}) : null;
const api = supabase ? authenticatedClient(
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000", supabase.auth,
) : null;

const tabs = ["Overview", "Scans", "Anomalies", "Tasks"] as const;
type Tab = typeof tabs[number];
type Data<T> = { value?: T; error?: string; loading: boolean; retry: () => void };

function useLoad<T>(load: () => Promise<T>, key: string, refresh = 0): Data<T> {
  const [revision, setRevision] = useState(0);
  const [state, setState] = useState<Omit<Data<T>, "retry"> & { key: string }>({ loading: true, key });
  useEffect(() => {
    let current = true;
    load().then(
      (value) => { if (current) setState({ value, loading: false, key }); },
      (error: Error) => {
        if (current) setState((previous) => ({
          value: previous.key === key ? previous.value : undefined, error: error.message, loading: false, key,
        }));
      },
    );
    return () => { current = false; };
    // The key describes the complete query, including the current view and resource.
  }, [key, revision, refresh]);
  return {
    ...(state.key === key ? state : { loading: true }),
    retry: () => {
      setState((previous) => ({ ...previous, loading: true }));
      setRevision((value) => value + 1);
    },
  };
}

function State<T>({ data, children, placeholder }: { data: Data<T>; children: (value: T) => ReactNode; placeholder?: string }) {
  const error = data.error && <div className="blank" role="alert">{data.error} <button onClick={data.retry}>Retry</button></div>;
  if (data.value !== undefined) return <>{error}{children(data.value)}</>;
  if (data.loading) return <div role="status" className={placeholder ? "loading-region" : "blank"}>
    <span className={placeholder ? "sr-only" : undefined}>Loading store data…</span>
    {placeholder && <div className={`placeholder placeholder-${placeholder}`} aria-hidden="true"><i /><i /><i /></div>}
  </div>;
  return error ?? null;
}

function Wordmark() {
  return <div className="wordmark"><span aria-hidden="true" className="mark"><i /><i /><i /></span>ShelfPilot</div>;
}

function Login({ configured }: { configured: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!supabase) return;
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const result = await supabase.auth.signInWithPassword({
        email: String(form.get("email")), password: String(form.get("password")),
      });
      if (result.error) setError("Sign-in failed. Check your demo account details and try again.");
    } catch {
      setError("Could not reach the sign-in service. Try again.");
    } finally {
      setBusy(false);
    }
  }
  return <main className="login"><div className="login-panel">
    <Wordmark /><h1>Manager sign-in</h1>
    <p>Open your store’s shelf scans and assigned work.</p>
    {!configured && <p role="alert">Configure the development sign-in service to continue.</p>}
    <form onSubmit={submit}>
      <label>Email<input name="email" type="email" required autoComplete="username" /></label>
      <label>Password<input name="password" type="password" required autoComplete="current-password" /></label>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="primary" disabled={busy || !configured}>{busy ? "Signing in…" : "Sign in"}</button>
    </form>
  </div></main>;
}

function Account({ client }: { client: Client }) {
  const identity = useLoad(async () => Promise.all([
    read(client.GET("/v1/me")), read(client.GET("/v1/stores")),
  ]), "identity");
  const [selected, select] = useState("");
  return <State data={identity}>{([me, stores]) => {
    const available = stores.items.filter((store) => me.memberships.some(
      (membership) => membership.store_id === store.id && membership.role !== "ASSOCIATE",
    ));
    const store = available.find((option) => option.id === selected) ?? available[0];
    return store ? <Workspace key={store.id} client={client} user={me} store={store}
      stores={available} select={select} /> :
      <main className="login"><div className="login-panel"><Wordmark /><h1>No manager stores</h1>
        <p>Sign in with an account that has an active manager or admin membership.</p>
        <button onClick={() => void supabase?.auth.signOut({ scope: "local" })}>Sign out</button>
      </div></main>;
  }}</State>;
}

export default function Page() {
  const session = useSession(supabase);
  if (!supabase || !api) return <Login configured={false} />;
  if (session === undefined) return <main className="login" role="status">Checking your session…</main>;
  return session ? <Account key={session.user.id} client={api} /> : <Login configured />;
}

function Status({ value }: { value: string }) {
  const text = value === "OK" ? "Coverage complete" : value === "DONE" ? "Completed" :
    value.toLowerCase().replaceAll("_", " ");
  return <span className={`status status-${value.toLowerCase()}`}>{text}</span>;
}

function Workspace({ client, user, store, stores, select }: {
  client: Client; user: Wire["CurrentUser"]; store: Wire["Store"];
  stores: Wire["Store"][]; select: (id: string) => void;
}) {
  const [tab, setTab] = useState<Tab>("Overview");
  const [scanId, setScanId] = useState("");
  const [revision, setRevision] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  const returning = useRef(false);
  const view = scanId || tab;
  const previousView = useRef(view);
  useEffect(() => {
    if (previousView.current !== view) {
      previousView.current = view;
      if (returning.current && opener.current?.isConnected) opener.current.focus();
      else heading.current?.focus();
      returning.current = false;
    }
  }, [view]);
  const path = { store_id: store.id };
  const reference = useLoad(() => Promise.all([
    read(client.GET("/v1/stores/{store_id}/shelves", { params: { path } })),
    read(client.GET("/v1/stores/{store_id}/catalog", { params: { path } })),
  ]), store.id, revision);
  const shelves = new Map(reference.value?.[0].items.map((shelf) => [shelf.id, shelf.code]));
  const products = new Map(reference.value?.[1].items.map((product) => [product.id, product.name]));
  function openScan(id: string, trigger: HTMLButtonElement) { opener.current = trigger; setScanId(id); }
  return <div className="shell">
    <aside className="rail">
      <Wordmark />
      <label className="store-label">Store<select value={store.id} onChange={(event) => select(event.target.value)}>
        {stores.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}
      </select></label>
      <nav aria-label="Store operations">
        {tabs.map((item) => <button key={item} aria-current={(scanId ? "Scans" : tab) === item ? "page" : undefined}
          onClick={() => { setTab(item); setScanId(""); }}>{item}</button>)}
      </nav>
      <div className="rail-footer"><strong>{user.display_name}</strong>
        <button onClick={() => void supabase?.auth.signOut({ scope: "local" })}>Sign out</button>
      </div>
    </aside>
    <main className="work">
      <header className="workspace-header"><div><h1 ref={heading} tabIndex={-1}>
        {scanId ? "Scan evidence" : tab === "Overview" ? "Store overview" : tab}</h1>
        <p>{store.name} <span aria-hidden="true">/</span> {store.code}</p></div>
        <button className="text-action" onClick={() => setRevision((value) => value + 1)}>Refresh</button>
      </header>
      {reference.error && <p role="alert" className="error">Shelf and product names could not be loaded.</p>}
      <div className="view-content" hidden={Boolean(scanId)}>
        {tab === "Overview" && <Overview refresh={revision} client={client} store={store} shelves={shelves} open={openScan} />}
        {tab === "Scans" && <Scans refresh={revision} client={client} store={store} shelves={shelves} open={openScan} />}
        {tab === "Anomalies" && <Anomalies refresh={revision} client={client} store={store.id} open={openScan} />}
        {tab === "Tasks" && <Tasks refresh={revision} client={client} store={store} shelves={shelves} products={products} />}
      </div>
      {scanId && <ScanDetail key={scanId} refresh={revision} client={client} store={store} scanId={scanId}
        products={products} back={() => { returning.current = true; setScanId(""); }}
        backLabel={tab === "Overview" ? "Back to overview" : tab === "Anomalies" ? "Back to anomalies" : "Back to scans"} />}
    </main>
  </div>;
}

function Overview({ client, store, shelves, open, refresh }: {
  client: Client; store: Wire["Store"]; shelves: Map<string, string>; open: (id: string, trigger: HTMLButtonElement) => void; refresh: number;
}) {
  const metrics = useLoad(() => read(client.GET("/v1/stores/{store_id}/metrics/summary", {
    params: { path: { store_id: store.id } },
  })), store.id, refresh);
  return <>
    <State data={metrics} placeholder="summary">{(data) => <section className="summary reveal" aria-label="Store metrics">
      <dl>
        <div><dt>Scans today</dt><dd>{data.scans_today}</dd><small>{data.scan_failures_today} failed</small></div>
        <div><dt>Open anomalies</dt><dd>{data.open_anomalies}</dd></div>
        <div><dt>Open tasks</dt><dd>{data.tasks_open}</dd><small>{data.tasks_in_progress} in progress</small></div>
        <div><dt>Completed tasks</dt><dd>{data.tasks_done}</dd><small>{data.tasks_cancelled} cancelled</small></div>
      </dl>
      <p>Updated {new Date(data.computed_at).toLocaleTimeString([], { timeZone: data.timezone })}
        {" · "}Store time ({data.timezone})</p>
    </section>}</State>
    <section className="scan-section"><h2>Recent scans</h2><Scans client={client} store={store}
      shelves={shelves} open={open} refresh={refresh} recent /></section>
  </>;
}

function Scans({ client, store, shelves, open, refresh, recent = false }: {
  client: Client; store: Wire["Store"]; shelves: Map<string, string>; open: (id: string, trigger: HTMLButtonElement) => void;
  refresh: number; recent?: boolean;
}) {
  const [status, setStatus] = useState<Wire["ScanStatus"] | "">("");
  const [cursor, setCursor] = useState<string>();
  const data = useLoad(() => read(client.GET("/v1/stores/{store_id}/scans", { params: {
    path: { store_id: store.id }, query: { limit: recent ? 5 : 20, status: status || undefined, cursor },
  } })), `${store.id}/${status}/${cursor ?? ""}`, refresh);
  return <>
    {!recent && <label className="filter">Scan status<select value={status}
      onChange={(event) => { setStatus(event.target.value as typeof status); setCursor(undefined); }}>
      <option value="">All scans</option>{["CREATED", "UPLOADED", "QUEUED", "PROCESSING", "ANALYZED", "FAILED"].map(
        (state) => <option key={state} value={state}>{state.toLowerCase()}</option>,
      )}</select></label>}
    <State data={data} placeholder="rows">{(scans) => <>
      {scans.items.length ? <div className="table-wrap reveal"><table className="scan-table">
        <thead><tr><th>Shelf</th><th>Scan status</th><th>Issues</th><th>Captured <span className="store-time">(store time)</span></th></tr></thead>
        <tbody>{scans.items.map((scan) => <tr key={scan.id}>
          <th scope="row"><button className="scan-link"
            aria-label={`Open scan for ${shelves.get(scan.shelf_id) ?? "shelf"}, ${new Date(scan.created_at).toLocaleString([], { timeZone: store.timezone })}`}
            onClick={(event) => open(scan.id, event.currentTarget)}>
            {shelves.get(scan.shelf_id) ?? "Shelf"}
          </button></th>
          <td><Status value={scan.quality_status ?? scan.status} /></td>
          <td>{scan.anomaly_count}</td>
          <td><time dateTime={scan.created_at}>{new Date(scan.created_at).toLocaleString([], {
            timeZone: store.timezone, month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
          })}</time></td>
        </tr>)}</tbody>
      </table></div> : <p className="blank">No scans in this view. Capture a shelf on Android to get started.</p>}
      {!recent && <Paging cursor={cursor} next={scans.next_cursor} set={setCursor} />}
    </>}</State>
  </>;
}

function Paging({ cursor, next, set }: {
  cursor?: string; next: string | null; set: (cursor?: string) => void;
}) {
  if (!cursor && !next) return null;
  return <div className="row actions">
    {cursor && <button onClick={() => set()}>First page</button>}
    {next && <button onClick={() => set(next)}>Next page</button>}
  </div>;
}

function Anomalies({ client, store, open, refresh }: {
  client: Client; store: string; open: (id: string, trigger: HTMLButtonElement) => void; refresh: number;
}) {
  const [cursor, setCursor] = useState<string>();
  const data = useLoad(() => read(client.GET("/v1/stores/{store_id}/anomalies", {
    params: { path: { store_id: store }, query: { cursor, limit: 20 } },
  })), cursor ?? store, refresh);
  return <State data={data}>{(items) => <section className="panel">
    <h2>Shelf discrepancies</h2>
    {items.items.length ? <ul className="data-list">{items.items.map((item) => <li key={item.id}>
      <div><strong>{item.type.toLowerCase().replaceAll("_", " ")}</strong>
        <p>{item.observed_facings} visible / {item.expected_facings} expected</p></div>
      <Status value={item.status} /><button onClick={(event) => open(item.scan_id, event.currentTarget)}>Review evidence</button>
    </li>)}</ul> : <p className="blank">No shelf discrepancies to review.</p>}
    <Paging cursor={cursor} next={items.next_cursor} set={setCursor} />
  </section>}</State>;
}

function ScanDetail({ client, store, scanId, products, back, backLabel, refresh }: {
  client: Client; store: Wire["Store"]; scanId: string; products: Map<string, string>; back: () => void; backLabel: string; refresh: number;
}) {
  const path = { store_id: store.id, scan_id: scanId };
  const data = useLoad(async () => {
    const scan = await read(client.GET("/v1/stores/{store_id}/scans/{scan_id}", { params: { path } }));
    if (!scan.evidence_metadata) return { scan, detections: [], anomalies: [] };
    const [detections, anomalies] = await Promise.all([
      read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/detections", { params: { path } })),
      read(client.GET("/v1/stores/{store_id}/anomalies", {
        params: { path: { store_id: store.id }, query: { scan_id: scanId } },
      })),
    ]);
    return { scan, detections: detections.items, anomalies: anomalies.items };
  }, scanId, refresh);
  return <><button className="back text-action" onClick={back}>{backLabel}</button>
    <State data={data} placeholder="evidence">{({ scan, detections, anomalies }) => {
      const meta = scan.evidence_metadata;
      const message = reason(scan);
      if (!meta) return <section className="panel">
        <Status value={scan.status} />
        <p>{message ?? (scan.status === "CREATED" ? "Waiting for the associate to upload a photo." :
          "The photo is being processed. Refresh to check for findings.")}</p>
      </section>;
      return <div className="evidence-grid reveal">
        <ScanPhoto client={client} scan={scan} meta={meta} detections={detections} refresh={refresh} />
        <section className="panel findings"><h2>Findings</h2>
          {message && <p className="notice">{message}{meta?.quality_reason_codes.includes("UNSUPPORTED_FIXTURE") &&
            " Choose a supplied fixture JPEG to see a fixture result."}</p>}
          {anomalies.length ? anomalies.map((item) => {
            const slot = meta?.planogram_snapshot.slots.find((entry) => entry.id === item.planogram_slot_id);
            return <div className="notice" key={item.id}><strong>{slot ? `Slot ${String.fromCharCode(65 + slot.col_no)} · ` : ""}
              Missing-facing candidate</strong>
              <span className="facing-count">{item.observed_facings} visible / {item.expected_facings} expected</span></div>;
          }) : <p>No discrepancy candidates.</p>}
          <Status value={scan.quality_status ?? scan.status} />
          {anomalies.length > 0 && <p>Counts describe visible shelf facings.</p>}
          {meta && <><h3>Frozen planogram · v{meta.planogram_snapshot.version_number}</h3>
            <ul className="simple-list">{meta.planogram_snapshot.slots.map((slot) => <li key={slot.id}>
              Slot {String.fromCharCode(65 + slot.col_no)} · {products.get(slot.product_id) ?? "Product"} · {slot.expected_facings} expected
            </li>)}</ul></>}
          <h3>Detections</h3>
          {detections.length ? <ol className="simple-list numbered">{detections.map((item) => <li key={item.id}>
            {item.sku_id ? products.get(item.sku_id) ?? "Catalog item" : "Unknown product"} · {item.confidence_band.toLowerCase()}
          </li>)}</ol> : <p>No detections.</p>}
        </section>
      </div>;
    }}</State>
  </>;
}

function ScanPhoto({ client, scan, meta, detections, refresh }: {
  client: Client; scan: Wire["Scan"]; meta: NonNullable<Wire["Scan"]["evidence_metadata"]>;
  detections: Wire["Detection"][]; refresh: number;
}) {
  const [overlay, setOverlay] = useState(true);
  const [failedUrl, setFailedUrl] = useState("");
  const photo = useRef<HTMLDivElement>(null);
  const retry = useRef<HTMLButtonElement>(null);
  const image = useLoad(() => read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/image-access", {
    params: { path: { store_id: scan.store_id, scan_id: scan.id } },
  })), scan.id, refresh);
  const url = image.value?.url;
  const unavailable = Boolean(image.error || (url && url === failedUrl));
  return <section className="photo-panel" aria-label="Shelf photo">
    <div ref={photo} tabIndex={-1} className="photo" role="group" aria-label="Photo evidence"
      style={{ aspectRatio: `${meta.oriented_image_width} / ${meta.oriented_image_height}` }}>
      {url && !unavailable && !image.loading && <>
        <img src={url} alt={`Shelf photo with ${detections.length} detections. Details follow.`}
          onError={() => setFailedUrl(url)} />
        {overlay && detections.map((item, index) => <span key={item.id} aria-hidden="true"
          className="box" style={boxPercent(item.bbox_normalized)}><b>{index + 1}</b></span>)}
      </>}
      {(!url || unavailable || image.loading) && <div className="photo-message">
        <p role={unavailable && !image.loading ? "alert" : "status"}>{image.loading ?
          "Opening private photo…" : "Couldn’t open the private photo."}</p>
        {unavailable && <button ref={retry} aria-disabled={image.loading} onClick={() => {
          if (image.loading) return;
          if (document.activeElement === retry.current) photo.current?.focus();
          setFailedUrl(""); image.retry();
        }}>Retry photo</button>}
      </div>}
    </div>
    <div className="photo-caption row">
      <p className="provenance">{scan.inference_source === "fixture" ?
        `Fixture evidence · ${scan.model_version}` : "Phase 1 fixture demo"}</p>
      {detections.length > 0 && <label className="toggle"><input type="checkbox" checked={overlay}
        onChange={(event) => setOverlay(event.target.checked)} /> Show boxes</label>}
    </div>
  </section>;
}

function Tasks({ client, store, shelves, products, refresh }: {
  client: Client; store: Wire["Store"]; shelves: Map<string, string>; products: Map<string, string>; refresh: number;
}) {
  const [cursor, setCursor] = useState<string>();
  const [updates, update] = useState<Record<string, string>>({});
  const [saved, setSaved] = useState<Record<string, Wire["Task"]>>({});
  const [busy, setBusy] = useState("");
  const submitting = useRef(false);
  const [messages, setMessages] = useState<Record<string, { text: string; error?: boolean } | undefined>>({});
  const params = { store_id: store.id };
  const loadPage = () => read(client.GET("/v1/stores/{store_id}/tasks", {
    params: { path: params, query: { limit: 20, cursor } },
  }));
  const data = useLoad(loadPage, cursor ?? store.id, refresh);
  async function assign(task: Wire["Task"], form: HTMLFormElement) {
    if (submitting.current) return;
    submitting.current = true;
    setBusy(task.id);
    const message = (text: string, error = false) => setMessages((previous) => ({ ...previous, [task.id]: { text, error } }));
    setMessages((previous) => ({ ...previous, [task.id]: undefined }));
    try {
      const changed = await read(client.PATCH("/v1/stores/{store_id}/tasks/{task_id}", {
        params: { path: { ...params, task_id: task.id }, header: { "If-Match": `"${task.version}"` } },
        body: { assignee_user_id: updates[task.id]?.trim() || null },
      }));
      setSaved((previous) => ({ ...previous, [task.id]: changed }));
      update((previous) => ({ ...previous, [task.id]: changed.assignee_user_id ?? "" }));
      message("Assignment saved.");
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        try {
          const latest = (await loadPage()).items.find((item) => item.id === task.id);
          if (latest) {
            if (latest.status !== "OPEN" && form.contains(document.activeElement)) {
              document.getElementById(`task-status-${task.id}`)?.focus();
            }
            setSaved((previous) => ({ ...previous, [task.id]: latest }));
          }
          message(latest ? "The task changed. Review its current status and assignee." :
            "This task moved off the current page. Refresh the list before trying again.", true);
        } catch {
          message("The task changed. Refresh the list before trying again.", true);
        }
      } else if (error instanceof ApiError && error.problem?.details.reason_code === "INVALID_ASSIGNEE") {
        message("Enter the UUID of an active member of this store.", true);
      } else message("Could not save assignment. Check the member UUID and try again.", true);
    } finally {
      submitting.current = false;
      setBusy("");
    }
  }
  return <section className="panel"><h2>Restocking work</h2>
    <p>Assign seeded demo work by entering an active store member’s UUID.</p>
    <State data={data} placeholder="rows">{(tasks) => <>
      {tasks.items.length ? <div className="table-wrap"><table className="task-table">
        <thead><tr><th>Shelf and product</th><th>Facings</th><th>Status</th><th>Assignee</th></tr></thead>
        <tbody>{tasks.items.map((row) => {
          const task = (saved[row.id]?.version ?? 0) > row.version ? saved[row.id] : row;
          const message = messages[task.id];
          return <tr key={task.id}>
          <th scope="row">{shelves.get(task.shelf_id) ?? "Shelf"} · {products.get(task.product_id) ?? "Product"}
            <small className="task-date">{new Date(task.created_at).toLocaleString([], { timeZone: store.timezone })}</small></th>
          <td>{task.quantity}</td><td id={`task-status-${task.id}`} tabIndex={-1}><Status value={task.status} /></td>
          <td>{task.status === "OPEN" ? <form className="assignment" onSubmit={(event) => {
            event.preventDefault(); void assign(task, event.currentTarget);
          }}>
            <input aria-label="Assignee UUID" aria-describedby={message ? `assignment-${task.id}` : undefined} placeholder="Member UUID"
              readOnly={busy === task.id} value={updates[task.id] ?? task.assignee_user_id ?? ""}
              onChange={(event) => update({ ...updates, [task.id]: event.target.value })} />
            <button className="primary" aria-disabled={Boolean(busy)}>
              {busy === task.id ? <><span aria-hidden="true" className="saving-dot" />Saving…</> : "Save assignment"}
            </button>
            {message?.error && <small>Current assignee · {task.assignee_user_id ?? "Unassigned"}</small>}
          </form> : <span className="uuid">{task.assignee_user_id ?? "Unassigned"}</span>}
          <p id={`assignment-${task.id}`} className={message?.error ? "error" : "assignment-status"}
            role={message?.error ? "alert" : "status"}>{message?.text ?? (busy === task.id ? "Saving assignment…" : "")}</p></td>
        </tr>; })}</tbody>
      </table></div> : <p className="blank">No restocking tasks for this store.</p>}
      <Paging cursor={cursor} next={tasks.next_cursor} set={setCursor} />
    </>}</State>
  </section>;
}
