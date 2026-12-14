"use client";

import { ApiError, boxPercent, read, reason, type Client, type Wire } from "@shelfpilot/client";
import { authenticatedClient, useSession } from "@shelfpilot/client/session";
import { createClient } from "@supabase/supabase-js";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";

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

function useLoad<T>(load: () => Promise<T>, key: string): Data<T> {
  const [revision, setRevision] = useState(0);
  const [state, setState] = useState<Omit<Data<T>, "retry"> & { key: string }>({ loading: true, key });
  useEffect(() => {
    let current = true;
    load().then(
      (value) => { if (current) setState({ value, loading: false, key }); },
      (error: Error) => { if (current) setState({ error: error.message, loading: false, key }); },
    );
    return () => { current = false; };
    // The key describes the complete query, including the current view and resource.
  }, [key, revision]);
  return {
    ...(state.key === key ? state : { loading: true }),
    retry: () => { setState({ loading: true, key }); setRevision((value) => value + 1); },
  };
}

function State<T>({ data, children }: { data: Data<T>; children: (value: T) => ReactNode }) {
  if (data.loading) return <div className="blank" role="status">Loading store data…</div>;
  if (data.error) return <div className="blank" role="alert">{data.error} <button onClick={data.retry}>Retry</button></div>;
  return data.value === undefined ? null : children(data.value);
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
  return <span className={`status status-${value.toLowerCase()}`}>{value.toLowerCase().replaceAll("_", " ")}</span>;
}

function Workspace({ client, user, store, stores, select }: {
  client: Client; user: Wire["CurrentUser"]; store: Wire["Store"];
  stores: Wire["Store"][]; select: (id: string) => void;
}) {
  const [tab, setTab] = useState<Tab>("Overview");
  const [scanId, setScanId] = useState("");
  const [revision, setRevision] = useState(0);
  const path = { store_id: store.id };
  const reference = useLoad(() => Promise.all([
    read(client.GET("/v1/stores/{store_id}/shelves", { params: { path } })),
    read(client.GET("/v1/stores/{store_id}/catalog", { params: { path } })),
  ]), store.id);
  const shelves = new Map(reference.value?.[0].items.map((shelf) => [shelf.id, shelf.code]));
  const products = new Map(reference.value?.[1].items.map((product) => [product.id, product.name]));
  function openScan(id: string) { setScanId(id); setTab("Scans"); }
  return <div className="shell">
    <aside className="rail">
      <Wordmark />
      <label className="store-label">Store<select value={store.id} onChange={(event) => select(event.target.value)}>
        {stores.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}
      </select></label>
      <nav aria-label="Store operations">
        {tabs.map((item) => <button key={item} aria-current={tab === item ? "page" : undefined}
          onClick={() => { setTab(item); setScanId(""); }}>{item}</button>)}
      </nav>
      <div className="rail-footer"><strong>{user.display_name}</strong>
        <button onClick={() => void supabase?.auth.signOut({ scope: "local" })}>Sign out</button>
      </div>
    </aside>
    <main className="work">
      <header className="workspace-header"><div><h1>{scanId ? "Scan evidence" : tab === "Overview" ? "Store overview" : tab}</h1>
        <p>{store.name} <span aria-hidden="true">/</span> {store.code}</p></div>
        <button onClick={() => { setRevision((value) => value + 1); reference.retry(); }}>Refresh</button>
      </header>
      {reference.error && <p role="alert" className="error">Shelf and product names could not be loaded.</p>}
      {tab === "Overview" && <Overview key={revision} client={client} store={store} shelves={shelves} open={openScan} />}
      {tab === "Scans" && (scanId ?
        <ScanDetail key={`${scanId}-${revision}`} client={client} store={store} scanId={scanId}
          products={products} back={() => setScanId("")} /> :
        <Scans key={revision} client={client} store={store} shelves={shelves} open={openScan} />)}
      {tab === "Anomalies" && <Anomalies key={revision} client={client} store={store.id} open={openScan} />}
      {tab === "Tasks" && <Tasks key={revision} client={client} store={store} shelves={shelves} products={products} />}
    </main>
  </div>;
}

function Overview({ client, store, shelves, open }: {
  client: Client; store: Wire["Store"]; shelves: Map<string, string>; open: (id: string) => void;
}) {
  const metrics = useLoad(() => read(client.GET("/v1/stores/{store_id}/metrics/summary", {
    params: { path: { store_id: store.id } },
  })), store.id);
  return <>
    <State data={metrics}>{(data) => <section className="summary" aria-label="Store metrics">
      <dl>
        <div><dt>Scans today</dt><dd>{data.scans_today}</dd><small>{data.scan_failures_today} failed</small></div>
        <div><dt>Open anomalies</dt><dd>{data.open_anomalies}</dd><small>Visible-facing candidates</small></div>
        <div><dt>Open tasks</dt><dd>{data.tasks_open}</dd><small>{data.tasks_in_progress} in progress</small></div>
        <div><dt>Completed tasks</dt><dd>{data.tasks_done}</dd><small>{data.tasks_cancelled} cancelled</small></div>
      </dl>
      <p>Updated {new Date(data.computed_at).toLocaleTimeString([], { timeZone: data.timezone })}
        {" · "}Store time ({data.timezone})</p>
    </section>}</State>
    <section className="panel"><h2>Recent scans</h2><Scans client={client} store={store}
      shelves={shelves} open={open} recent /></section>
  </>;
}

function Scans({ client, store, shelves, open, recent = false }: {
  client: Client; store: Wire["Store"]; shelves: Map<string, string>; open: (id: string) => void; recent?: boolean;
}) {
  const [status, setStatus] = useState<Wire["ScanStatus"] | "">("");
  const [cursor, setCursor] = useState<string>();
  const data = useLoad(() => read(client.GET("/v1/stores/{store_id}/scans", { params: {
    path: { store_id: store.id }, query: { limit: recent ? 5 : 20, status: status || undefined, cursor },
  } })), `${store.id}/${status}/${cursor ?? ""}`);
  return <>
    {!recent && <label className="filter">Scan status<select value={status}
      onChange={(event) => { setStatus(event.target.value as typeof status); setCursor(undefined); }}>
      <option value="">All scans</option>{["CREATED", "UPLOADED", "QUEUED", "PROCESSING", "ANALYZED", "FAILED"].map(
        (state) => <option key={state} value={state}>{state.toLowerCase()}</option>,
      )}</select></label>}
    <State data={data}>{(scans) => <>
      {scans.items.length ? <div className="table-wrap"><table>
        <thead><tr><th>Shelf</th><th>Status</th><th>Quality</th><th>Issues</th><th>Captured (store time)</th><th>Evidence</th></tr></thead>
        <tbody>{scans.items.map((scan) => <tr key={scan.id}>
          <th scope="row">{shelves.get(scan.shelf_id) ?? "Shelf"}</th><td><Status value={scan.status} /></td>
          <td>{scan.quality_status ? <Status value={scan.quality_status} /> : "—"}</td>
          <td>{scan.anomaly_count}</td><td>{new Date(scan.created_at).toLocaleString([], { timeZone: store.timezone })}</td>
          <td><button aria-label={`Open scan ${scan.id}`} onClick={() => open(scan.id)}>Open scan</button></td>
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

function Anomalies({ client, store, open }: { client: Client; store: string; open: (id: string) => void }) {
  const [cursor, setCursor] = useState<string>();
  const data = useLoad(() => read(client.GET("/v1/stores/{store_id}/anomalies", {
    params: { path: { store_id: store }, query: { cursor, limit: 20 } },
  })), cursor ?? store);
  return <State data={data}>{(items) => <section className="panel">
    <h2>Shelf discrepancies</h2>
    {items.items.length ? <ul className="data-list">{items.items.map((item) => <li key={item.id}>
      <div><strong>{item.type.toLowerCase().replaceAll("_", " ")}</strong>
        <p>{item.observed_facings} visible / {item.expected_facings} expected</p></div>
      <Status value={item.status} /><button onClick={() => open(item.scan_id)}>Review evidence</button>
    </li>)}</ul> : <p className="blank">No shelf discrepancies to review.</p>}
    <Paging cursor={cursor} next={items.next_cursor} set={setCursor} />
  </section>}</State>;
}

function ScanDetail({ client, store, scanId, products, back }: {
  client: Client; store: Wire["Store"]; scanId: string; products: Map<string, string>; back: () => void;
}) {
  const [overlay, setOverlay] = useState(true);
  const [imageError, setImageError] = useState(false);
  const path = { store_id: store.id, scan_id: scanId };
  const data = useLoad(async () => {
    const scan = await read(client.GET("/v1/stores/{store_id}/scans/{scan_id}", { params: { path } }));
    if (!scan.evidence_metadata) return { scan, detections: [], anomalies: [], image: undefined };
    const [image, detections, anomalies] = await Promise.all([
      read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/image-access", { params: { path } })),
      read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/detections", { params: { path } })),
      read(client.GET("/v1/stores/{store_id}/anomalies", {
        params: { path: { store_id: store.id }, query: { scan_id: scanId } },
      })),
    ]);
    return { scan, detections: detections.items, anomalies: anomalies.items, image };
  }, scanId);
  return <><button className="back" onClick={back}>Back to scans</button>
    <State data={data}>{({ scan, detections, anomalies, image }) => {
      const meta = scan.evidence_metadata;
      const message = reason(scan);
      return <div className="evidence-grid">
        <section className="panel photo-panel"><div className="row"><h2>Shelf photo</h2>
          {meta && <label className="toggle"><input type="checkbox" checked={overlay}
            onChange={(event) => setOverlay(event.target.checked)} /> Show boxes</label>}</div>
          {image && meta && !imageError ? <div className="photo"
            style={{ aspectRatio: `${meta.oriented_image_width} / ${meta.oriented_image_height}` }}>
            <img src={image.url} alt={`Shelf photo with ${detections.length} detected facings. Details follow.`}
              onError={() => setImageError(true)} />
            {overlay && detections.map((item, index) => <span key={item.id} aria-hidden="true"
              className="box" style={boxPercent(item.bbox_normalized)}><b>{index + 1}</b></span>)}
          </div> : <div className="blank" role={imageError ? "alert" : "status"}>
            {imageError ? "The private image could not be loaded. Refresh to request access again." :
              message ?? "Evidence will appear after the scan is analyzed."}
            <button onClick={() => { setImageError(false); data.retry(); }}>Refresh evidence</button>
          </div>}
          {scan.inference_source === "fixture" && <p className="provenance">Fixture evidence · {scan.model_version}</p>}
        </section>
        <section className="panel findings"><h2>Findings</h2>
          <Status value={scan.quality_status ?? scan.status} />
          {message && <p className="notice">{message}</p>}
          {anomalies.length ? anomalies.map((item) => {
            const slot = meta?.planogram_snapshot.slots.find((entry) => entry.id === item.planogram_slot_id);
            return <div className="notice" key={item.id}><strong>{slot ? `Slot ${String.fromCharCode(65 + slot.col_no)} · ` : ""}
              Missing-facing candidate</strong><br />{item.observed_facings} visible / {item.expected_facings} expected</div>;
          }) : <p>No discrepancy candidates.</p>}
          <p>Counts describe visible shelf facings.</p>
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

function Tasks({ client, store, shelves, products }: {
  client: Client; store: Wire["Store"]; shelves: Map<string, string>; products: Map<string, string>;
}) {
  const [cursor, setCursor] = useState<string>();
  const [updates, update] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const params = { store_id: store.id };
  const data = useLoad(() => read(client.GET("/v1/stores/{store_id}/tasks", {
    params: { path: params, query: { limit: 20, cursor } },
  })), cursor ?? store.id);
  async function assign(task: Wire["Task"]) {
    setBusy(task.id);
    setMessage("");
    try {
      await read(client.PATCH("/v1/stores/{store_id}/tasks/{task_id}", {
        params: { path: { ...params, task_id: task.id }, header: { "If-Match": `"${task.version}"` } },
        body: { assignee_user_id: updates[task.id]?.trim() || null },
      }));
      data.retry();
      setMessage("Assignment saved.");
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        data.retry();
        setMessage("The task changed. Review the refreshed task and try again.");
      } else if (error instanceof ApiError && error.problem?.details.reason_code === "INVALID_ASSIGNEE") {
        setMessage("Enter the UUID of an active member of this store.");
      } else setMessage(error instanceof Error ? error.message : "Could not save assignment.");
    } finally {
      setBusy("");
    }
  }
  return <section className="panel"><h2>Restocking work</h2>
    <p>Assign seeded demo work by entering an active store member’s UUID.</p>
    {message && <p role="status" className="notice">{message}</p>}
    <State data={data}>{(tasks) => <>
      {tasks.items.length ? <div className="table-wrap"><table>
        <thead><tr><th>Shelf and product</th><th>Facings</th><th>Status</th><th>Assignee</th></tr></thead>
        <tbody>{tasks.items.map((task) => <tr key={task.id}>
          <th scope="row">{shelves.get(task.shelf_id) ?? "Shelf"} · {products.get(task.product_id) ?? "Product"}
            <small className="task-date">{new Date(task.created_at).toLocaleString([], { timeZone: store.timezone })}</small></th>
          <td>{task.quantity}</td><td><Status value={task.status} /></td>
          <td>{task.status === "OPEN" ? <form className="assignment" onSubmit={(event) => { event.preventDefault(); void assign(task); }}>
            <input aria-label="Assignee UUID" placeholder="Member UUID" value={updates[task.id] ?? task.assignee_user_id ?? ""}
              onChange={(event) => update({ ...updates, [task.id]: event.target.value })} />
            <button className="primary" disabled={Boolean(busy)}>{busy === task.id ? "Saving…" : "Save assignment"}</button>
          </form> : <span className="uuid">{task.assignee_user_id ?? "Unassigned"}</span>}</td>
        </tr>)}</tbody>
      </table></div> : <p className="blank">No restocking tasks for this store.</p>}
      <Paging cursor={cursor} next={tasks.next_cursor} set={setCursor} />
    </>}</State>
  </section>;
}
