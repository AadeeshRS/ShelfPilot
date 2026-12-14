import "react-native-url-polyfill/auto";
import { ApiError, boxPercent, read, reason, type Client, type Wire } from "@shelfpilot/client";
import { authenticatedClient, useSession } from "@shelfpilot/client/session";
import { createClient } from "@supabase/supabase-js";
import { CameraView, useCameraPermissions } from "expo-camera";
import * as DocumentPicker from "expo-document-picker";
import * as SecureStore from "expo-secure-store";
import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  AppState, BackHandler, Image, Linking, Pressable, ScrollView, StatusBar, StyleSheet, Text,
  TextInput, useWindowDimensions, View,
} from "react-native";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import { clearPhoto, photoKey, preparePhoto, rememberPhoto, restorePhoto, uploadPhoto, type PendingPhoto } from "./scan-upload";

const provider = process.env.EXPO_PUBLIC_SUPABASE_URL;
const publishableKey = process.env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
const supabase = provider && publishableKey ? createClient(provider, publishableKey, {
  auth: {
    storage: {
      getItem: (key) => SecureStore.getItemAsync(key),
      setItem: (key, value) => SecureStore.setItemAsync(key, value),
      removeItem: (key) => SecureStore.deleteItemAsync(key),
    },
    autoRefreshToken: true, persistSession: true, detectSessionInUrl: false,
  },
}) : null;
const api = supabase ? authenticatedClient(
  process.env.EXPO_PUBLIC_API_URL ?? "http://127.0.0.1:8000", supabase.auth,
) : null;

type Tab = "Scan" | "History" | "Tasks";
type Screen = "shelves" | "photos" | "camera" | "preview" | "result";
const tabs: Tab[] = ["Scan", "History", "Tasks"];
const label = (value: string) => value.toLowerCase().replaceAll("_", " ");
const failure = (error: unknown) => error instanceof Error ? error.message : "Something went wrong. Try again.";

function Action({ text, press, secondary, disabled, selected }: {
  text: string; press: () => void; secondary?: boolean; disabled?: boolean; selected?: boolean;
}) {
  return <Pressable accessibilityRole="button" accessibilityState={{ disabled, selected }} disabled={disabled}
    onPress={press} style={({ pressed }) => [s.button, secondary && s.secondary,
      selected && s.selected, pressed && s.pressed, disabled && s.disabled]}>
    <Text style={[s.buttonText, secondary && s.secondaryText]}>{text}</Text>
  </Pressable>;
}

function Message({ children, error = false }: { children: ReactNode; error?: boolean }) {
  return <Text accessibilityLiveRegion={error ? "assertive" : "polite"} style={[s.notice, error && s.error]}>
    {children}
  </Text>;
}

function Login({ configured }: { configured: boolean }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function signIn() {
    if (!supabase) return;
    setError("");
    setBusy(true);
    try {
      const result = await supabase.auth.signInWithPassword({ email: email.trim(), password });
      if (result.error) setError("Sign-in failed. Check your demo account details.");
    } catch {
      setError("Could not reach the sign-in service. Try again.");
    } finally { setBusy(false); }
  }
  return <ScrollView contentContainerStyle={s.login} keyboardShouldPersistTaps="handled">
    <Text style={s.brandLarge}>ShelfPilot</Text>
    <Text accessibilityRole="header" style={s.title}>Associate sign-in</Text>
    <Text style={s.muted}>Scan shelves and see work assigned to you.</Text>
    {!configured && <Message error>Configure the development sign-in service.</Message>}
    <Text style={s.caption}>Email</Text>
    <TextInput accessibilityLabel="Email" style={s.input} autoCapitalize="none" autoComplete="email"
      keyboardType="email-address" value={email} onChangeText={setEmail} />
    <Text style={s.caption}>Password</Text>
    <TextInput accessibilityLabel="Password" style={s.input} secureTextEntry autoComplete="password"
      value={password} onChangeText={setPassword} onSubmitEditing={() => void signIn()} />
    {error ? <Message error>{error}</Message> : null}
    <Action text={busy ? "Signing in…" : "Sign in"} press={() => void signIn()}
      disabled={busy || !configured || !email || !password} />
  </ScrollView>;
}

export default function App() {
  const session = useSession(supabase);
  useEffect(() => {
    if (!supabase) return;
    const auth = supabase.auth;
    if (AppState.currentState === "active") void auth.startAutoRefresh();
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") void auth.startAutoRefresh();
      else void auth.stopAutoRefresh();
    });
    return () => { subscription.remove(); void auth.stopAutoRefresh(); };
  }, []);
  return <SafeAreaProvider><SafeAreaView style={s.safe} edges={["top", "bottom", "left", "right"]}>
    <StatusBar barStyle="dark-content" />
    {!api ? <Login configured={false} /> : session === undefined ? <Message>Checking your session…</Message> :
      session ? <Account key={session.user.id} client={api} /> : <Login configured />}
  </SafeAreaView></SafeAreaProvider>;
}

function Account({ client }: { client: Client }) {
  const [profile, setProfile] = useState<Wire["CurrentUser"]>();
  const [stores, setStores] = useState<Wire["Store"][]>([]);
  const [store, select] = useState<Wire["Store"]>();
  const [error, setError] = useState("");
  const [version, reload] = useState(0);
  useEffect(() => {
    let active = true;
    Promise.all([read(client.GET("/v1/me")), read(client.GET("/v1/stores"))]).then(
      ([me, list]) => { if (active) { setProfile(me); setStores(list.items); } },
      (problem) => { if (active) setError(failure(problem)); },
    );
    return () => { active = false; };
  }, [client, version]);
  if (store && profile) return <Work key={store.id} client={client} store={store}
    user={profile.user_id} changeStore={() => select(undefined)} />;
  return <><View style={s.top}><Text style={s.brand}>ShelfPilot</Text>
    <Action text="Sign out" secondary press={() => void supabase?.auth.signOut({ scope: "local" })} /></View>
    <ScrollView contentContainerStyle={s.content}>
      <Text accessibilityRole="header" style={s.title}>Choose a store</Text>
      {error ? <><Message error>{error}</Message><Action text="Retry" press={() => {
        setError(""); reload((value) => value + 1);
      }} /></> : !profile ? <Message>Loading your stores…</Message> :
        <><Text style={s.muted}>{profile.display_name}</Text>
          {!stores.length && <Message>No active stores are assigned to this account.</Message>}
          {stores.map((item) => <Action key={item.id} text={item.name} press={() => select(item)} />)}
        </>}
    </ScrollView></>;
}

function Work({ client, store, user, changeStore }: {
  client: Client; store: Wire["Store"]; user: string; changeStore: () => void;
}) {
  const [tab, setTab] = useState<Tab>("Scan");
  const [screen, setScreen] = useState<Screen>("shelves");
  const [shelves, setShelves] = useState<Wire["Shelf"][]>();
  const [catalog, setCatalog] = useState<Wire["Product"][]>([]);
  const [shelf, setShelf] = useState<Wire["Shelf"]>();
  const [plan, setPlan] = useState<Wire["Planogram"]>();
  const [history, setHistory] = useState<Wire["Scan"][]>();
  const [tasks, setTasks] = useState<Wire["Task"][]>();
  const [scan, setScan] = useState<Wire["Scan"]>();
  const [pending, setPending] = useState<PendingPhoto>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState("");
  const [reload, setReload] = useState(0);
  const [permission, requestPermission] = useCameraPermissions();
  const [cameraReady, setCameraReady] = useState(false);
  const camera = useRef<CameraView>(null);
  const cancelUpload = useRef<(() => Promise<void>) | null>(null);
  const { width } = useWindowDimensions();
  const path = { store_id: store.id };
  const savedKey = photoKey(user, store.id);
  const productName = (id: string | null) => id ? catalog.find((p) => p.id === id)?.name ?? "Catalog item" : "Unknown product";
  const shelfName = (id: string) => shelves?.find((item) => item.id === id)?.code ?? "Shelf";
  const refresh = () => { setError(""); setReload((value) => value + 1); };

  useEffect(() => {
    let active = true;
    const scoped = { store_id: store.id };
    Promise.all([
      read(client.GET("/v1/stores/{store_id}/shelves", { params: { path: scoped } })),
      read(client.GET("/v1/stores/{store_id}/catalog", { params: { path: scoped } })),
      restorePhoto(savedKey),
    ]).then(([shelfData, products, restored]) => {
      if (!active) return;
      setShelves(shelfData.items); setCatalog(products.items);
      if (restored) {
        setPending(restored); setShelf(shelfData.items.find((item) => item.id === restored.shelf));
        setScreen("preview");
      }
    }, (problem) => { if (active) setError(failure(problem)); });
    return () => { active = false; };
  }, [client, store.id, savedKey]);

  useEffect(() => {
    let active = true;
    const scoped = { store_id: store.id };
    if (tab === "History") {
      read(client.GET("/v1/stores/{store_id}/scans", { params: { path: scoped } })).then(
        (data) => { if (active) setHistory(data.items); },
        (problem) => { if (active) setError(failure(problem)); },
      );
    }
    if (tab === "Tasks") {
      read(client.GET("/v1/stores/{store_id}/tasks", { params: { path: scoped } })).then(
        (data) => { if (active) setTasks(data.items); },
        (problem) => { if (active) setError(failure(problem)); },
      );
    }
    return () => { active = false; };
  }, [client, store.id, tab, reload]);

  const scanId = scan?.id;
  const ongoing = scan && !["ANALYZED", "FAILED", "CREATED"].includes(scan.status);
  useEffect(() => {
    if (!scanId || !ongoing) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const next = await read(client.GET("/v1/stores/{store_id}/scans/{scan_id}", {
          params: { path: { store_id: store.id, scan_id: scanId! } },
        }));
        if (!active) return;
        setScan(next); setError("");
      } catch (problem) {
        if (active) setError(failure(problem));
      }
      if (active) timer = setTimeout(() => void poll(), 1800);
    }
    void poll();
    return () => { active = false; clearTimeout(timer); };
  }, [client, store.id, scanId, ongoing]);

  function back() {
    if (busy) return true;
    if (screen === "result") { setScreen("shelves"); setScan(undefined); return true; }
    if (tab !== "Scan") { setTab("Scan"); return true; }
    if (screen === "preview" || screen === "camera") { setScreen("photos"); return true; }
    if (screen === "photos") { setScreen("shelves"); return true; }
    return false;
  }
  useEffect(() => {
    const handler = BackHandler.addEventListener("hardwareBackPress", back);
    return () => handler.remove();
  });

  async function selectShelf(item: Wire["Shelf"]) {
    setShelf(item); setPlan(undefined); setError(""); setScreen("photos");
    try { setPlan(await read(client.GET("/v1/stores/{store_id}/shelves/{shelf_id}/planogram", {
      params: { path: { ...path, shelf_id: item.id } },
    }))); } catch (problem) { setError(failure(problem)); }
  }

  async function stage(uri: string) {
    if (!shelf) return;
    const next = await preparePhoto(uri, shelf.id);
    if (pending) await clearPhoto(savedKey, pending);
    await rememberPhoto(savedKey, next);
    setPending(next); setScreen("preview");
  }
  async function chooseFile() {
    setBusy(true); setError("");
    try {
      const chosen = await DocumentPicker.getDocumentAsync({ type: "image/jpeg", copyToCacheDirectory: true });
      if (!chosen.canceled) await stage(chosen.assets[0].uri);
    } catch (problem) { setError(failure(problem)); }
    finally { setBusy(false); }
  }
  async function openCamera() {
    setError("");
    const grant = permission?.granted ? permission : await requestPermission();
    if (!grant.granted) { setError("Camera access is off. Allow it in Android settings or choose a JPEG."); return; }
    setCameraReady(false); setScreen("camera");
  }
  async function takePhoto() {
    setBusy(true); setError("");
    try {
      const photo = await camera.current?.takePictureAsync({ quality: .8 });
      if (!photo) throw new Error("Camera did not return a photo. Try again.");
      await stage(photo.uri);
    } catch (problem) { setError(failure(problem)); }
    finally { setBusy(false); }
  }
  async function submit() {
    if (!pending) return;
    setBusy(true); setError(""); setProgress("Preparing private upload…");
    try {
      const next = await uploadPhoto(client, store.id, pending, async (value) => {
        await rememberPhoto(savedKey, value); setPending(value);
      }, (sent, total) => setProgress(total && sent < total ? `Uploading ${Math.floor(sent / total * 100)}%` :
        "Verifying photo…"), (cancel) => { cancelUpload.current = cancel; });
      await clearPhoto(savedKey, pending);
      setPending(undefined); setScan(next); setScreen("result");
    } catch (problem) { setError(failure(problem)); }
    finally { setBusy(false); }
  }
  async function progressTask(task: Wire["Task"]) {
    setBusy(true); setError("");
    try {
      const changed = await read(client.PATCH("/v1/stores/{store_id}/tasks/{task_id}", {
        params: { path: { ...path, task_id: task.id }, header: { "If-Match": `"${task.version}"` } },
        body: { status: task.status === "OPEN" ? "IN_PROGRESS" : "DONE" },
      }));
      setTasks((items) => items?.map((item) => item.id === changed.id ? changed : item));
    } catch (problem) {
      setError(problem instanceof ApiError && problem.status === 409 ?
        "This task changed. Review the updated task and try again." : failure(problem));
      setReload((value) => value + 1);
    } finally { setBusy(false); }
  }
  function navigate(target: Tab) {
    setError(""); setTab(target); setScan(undefined); setScreen(target === "Scan" && pending ? "preview" : "shelves");
  }

  return <View style={[s.flex, width >= 720 && s.expanded]}>
    <View style={s.top}><View><Text style={s.brand}>ShelfPilot</Text><Text style={s.muted}>{store.name}</Text></View>
      <Action text="Change store" secondary disabled={busy} press={changeStore} /></View>
    <ScrollView style={s.flex} contentContainerStyle={s.content} keyboardShouldPersistTaps="handled">
      {error ? <Message error>{error}</Message> : null}
      {screen === "result" && scan ? <>
        <Action text={tab === "History" ? "Back to history" : "Back to shelves"} secondary press={back} />
        <EvidenceView key={scan.id} client={client} scan={scan} productName={productName} />
      </> : tab === "Scan" ? <>
        {screen === "shelves" && <>
          <Text accessibilityRole="header" style={s.title}>Scan a shelf</Text>
          <Text style={s.muted}>Choose the shelf you want to capture.</Text>
          {!shelves && <Message>{error ? "Switch stores to retry shelf loading." : "Loading shelves…"}</Message>}
          {shelves?.length === 0 && <Message>No shelves are configured for this store.</Message>}
          {shelves?.map((item) => <Pressable key={item.id} accessibilityRole="button"
            accessibilityLabel={`Shelf ${item.code}, ${item.zone}`} onPress={() => void selectShelf(item)}
            style={s.listItem}><Text style={s.subheading}>{item.code}</Text><Text style={s.muted}>{item.zone}</Text></Pressable>)}
          {pending && <Action text="Resume upload" press={() => setScreen("preview")} />}
        </>}
        {screen === "photos" && <>
          <Text accessibilityRole="header" style={s.title}>Shelf {shelf?.code}</Text>
          {plan && <Text style={s.muted}>Planogram v{plan.version_number} · {plan.slots.length} slots</Text>}
          <Text style={s.muted}>Fit the entire shelf in the frame, including both ends.</Text>
          <Action text="Open camera" disabled={busy} press={() => void openCamera()} />
          {permission && !permission.granted && !permission.canAskAgain &&
            <Action text="Open Android settings" secondary press={() => void Linking.openSettings()} />}
          <Action text="Choose fixture JPEG" secondary disabled={busy} press={() => void chooseFile()} />
          <Action text="Back to shelves" secondary press={back} />
        </>}
        {screen === "camera" && <>
          <Text accessibilityRole="header" style={s.title}>Frame shelf {shelf?.code}</Text>
          <View style={s.camera}>
            <CameraView ref={camera} style={StyleSheet.absoluteFill} facing="back" onCameraReady={() => setCameraReady(true)}
              onMountError={() => setError("Could not open the camera. Try again or choose a JPEG.")} />
            <View pointerEvents="none" style={s.frame} />
          </View>
          <Action text={busy ? "Capturing…" : "Capture photo"} disabled={!cameraReady || busy} press={() => void takePhoto()} />
          <Action text="Back" secondary disabled={busy} press={back} />
        </>}
        {screen === "preview" && pending && <>
          <Text accessibilityRole="header" style={s.title}>Review photo</Text>
          <Image source={{ uri: pending.uri }} accessibilityLabel={`Preview for shelf ${shelfName(pending.shelf)}`}
            style={s.preview} resizeMode="contain" />
          <Text style={s.muted}>Shelf {shelfName(pending.shelf)} · JPEG · {Math.ceil(pending.size / 1024)} KB</Text>
          <Text style={s.muted}>Store members with permission can review this photo.</Text>
          {busy && <Message>{progress}</Message>}
          <Action text={pending.scanId ? "Retry upload" : "Upload photo"} disabled={busy} press={() => void submit()} />
          {busy ? <Action text="Pause upload" secondary press={() => void cancelUpload.current?.().catch(() => undefined)} /> :
            <Action text="Retake or choose another" secondary press={() => setScreen("photos")} />}
        </>}
      </> : tab === "History" ? <>
        <Text accessibilityRole="header" style={s.title}>Scan history</Text>
        <Action text="Refresh scans" secondary press={refresh} />
        {!history && !error && <Message>Loading scans…</Message>}
        {history?.length === 0 && <Message>No scans yet. Capture a shelf to get started.</Message>}
        {history?.map((item) => <Pressable key={item.id} accessibilityRole="button" style={s.listItem}
          accessibilityLabel={`Open ${shelfName(item.shelf_id)} scan ${item.id}`}
          onPress={() => { setScan(item); setScreen("result"); }}>
          <Text style={s.subheading}>{shelfName(item.shelf_id)} · {label(item.quality_status ?? item.status)}</Text>
          <Text style={s.muted}>{new Date(item.created_at).toLocaleString()} · {item.anomaly_count} issues</Text>
        </Pressable>)}
      </> : <>
        <Text accessibilityRole="header" style={s.title}>My tasks</Text>
        <Action text="Refresh tasks" secondary press={refresh} />
        {!tasks && !error && <Message>Loading assigned work…</Message>}
        {tasks?.length === 0 && <Message>There is no work assigned to you.</Message>}
        {tasks?.map((task) => <View key={task.id} style={s.card}>
          <Text style={s.subheading}>{productName(task.product_id)}</Text>
          <Text style={s.muted}>{shelfName(task.shelf_id)} · {task.quantity} facings · {label(task.status)}</Text>
          {["OPEN", "IN_PROGRESS"].includes(task.status) &&
            <Action text={task.status === "OPEN" ? "Start task" : "Complete task"} disabled={busy}
              press={() => void progressTask(task)} />}
        </View>)}
      </>}
    </ScrollView>
    <View style={s.nav}>{tabs.map((item) => <View key={item} style={s.tab}>
      <Action text={item} secondary selected={tab === item} disabled={busy} press={() => navigate(item)} />
    </View>)}</View>
  </View>;
}

function EvidenceView({ client, scan, productName }: {
  client: Client; scan: Wire["Scan"]; productName: (id: string | null) => string;
}) {
  const [details, setDetails] = useState<{
    image: Wire["ImageAccess"]; detections: Wire["Detection"][]; anomalies: Wire["Anomaly"][];
  }>();
  const [overlay, setOverlay] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const meta = scan.evidence_metadata;
  useEffect(() => {
    if (scan.status !== "ANALYZED") return;
    let active = true;
    const path = { store_id: scan.store_id, scan_id: scan.id };
    Promise.all([
      read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/image-access", { params: { path } })),
      read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/detections", { params: { path } })),
      read(client.GET("/v1/stores/{store_id}/anomalies", {
        params: { path: { store_id: scan.store_id }, query: { scan_id: scan.id } },
      })),
    ]).then(([image, detections, anomalies]) => {
      if (active) setDetails({ image, detections: detections.items, anomalies: anomalies.items });
    }, (problem) => { if (active) setError(failure(problem)); });
    return () => { active = false; };
  }, [client, scan.id, scan.store_id, scan.status, retry]);
  const message = reason(scan);
  return <>
    <Text accessibilityRole="header" style={s.title}>Scan result</Text>
    <Text style={s.subheading} accessibilityLiveRegion="polite">{label(scan.quality_status ?? scan.status)}</Text>
    {scan.inference_source === "fixture" && <Text style={s.provenance}>Fixture evidence · {scan.model_version}</Text>}
    {message ? <Message>{message}</Message> : null}
    {!meta && !message && <Message>{scan.status === "CREATED" ?
      "Upload is awaiting a photo. Resume it from the Scan tab." : "Processing your shelf photo…"}</Message>}
    {error ? <><Message error>{error}</Message>
      <Action text="Refresh evidence" secondary press={() => { setError(""); setRetry((value) => value + 1); }} /></> :
      meta && !details ? <Message>Loading private evidence…</Message> : null}
    {details && meta && <>
      <View style={[s.evidence, { aspectRatio: meta.oriented_image_width / meta.oriented_image_height }]}>
        <Image source={{ uri: details.image.url }} accessibilityLabel={`Shelf photo with ${details.detections.length} visible detections`}
          resizeMode="stretch" style={s.orientedPhoto} onError={() => setError("Could not open the private photo. Refresh evidence.")} />
        {overlay && details.detections.map((item, index) =>
          <View importantForAccessibility="no-hide-descendants" key={item.id} style={[s.box, boxPercent(item.bbox_normalized)]}>
            <Text style={s.boxIndex}>{index + 1}</Text>
          </View>)}
      </View>
      <Action text={overlay ? "Hide boxes" : "Show boxes"} secondary press={() => setOverlay((value) => !value)} />
      {details.anomalies.map((item) => {
        const slot = meta.planogram_snapshot.slots.find((entry) => entry.id === item.planogram_slot_id);
        return <Message key={item.id}>{slot ? `Slot ${String.fromCharCode(65 + slot.col_no)} · ` : ""}
          Missing-facing candidate. {item.observed_facings} visible / {item.expected_facings} expected.</Message>;
      })}
      {!details.anomalies.length && <Text style={s.muted}>No discrepancy candidates.</Text>}
      <Text style={s.muted}>Counts describe visible shelf facings.</Text>
      <Text style={s.subheading}>Detections</Text>
      {details.detections.map((item, index) => <Text key={item.id} style={s.body}>
        {index + 1}. {productName(item.sku_id)} · {label(item.confidence_band)}
      </Text>)}
      {!details.detections.length && <Text style={s.muted}>No detections.</Text>}
    </>}
  </>;
}

const s = StyleSheet.create({
  flex: { flex: 1 },
  safe: { flex: 1, backgroundColor: "#f1f4ef" },
  expanded: { alignSelf: "center", width: "100%", maxWidth: 740 },
  top: { paddingHorizontal: 20, paddingVertical: 12, borderBottomWidth: 1, borderColor: "#cdd8d0",
    flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 12 },
  content: { padding: 20, gap: 14, paddingBottom: 32 },
  login: { flexGrow: 1, justifyContent: "center", padding: 24, gap: 12 },
  brand: { color: "#173439", fontSize: 21, fontWeight: "800", letterSpacing: -0.5 },
  brandLarge: { color: "#2d545a", fontSize: 25, fontWeight: "800", marginBottom: 15 },
  title: { color: "#182d30", fontSize: 32, lineHeight: 38, fontWeight: "700", letterSpacing: -0.7 },
  subheading: { color: "#182d30", fontSize: 18, fontWeight: "700", textTransform: "capitalize" },
  caption: { color: "#182d30", fontSize: 14, fontWeight: "700" },
  muted: { color: "#4f6262", fontSize: 15, lineHeight: 22 },
  body: { color: "#182d30", fontSize: 15, lineHeight: 21 },
  input: { color: "#182d30", backgroundColor: "#fcfdf9", minHeight: 52, paddingHorizontal: 15,
    borderWidth: 1, borderColor: "#81938c", borderRadius: 12, fontSize: 16 },
  button: { backgroundColor: "#2d545a", borderColor: "#2d545a", borderWidth: 1, minHeight: 48,
    justifyContent: "center", alignItems: "center", paddingVertical: 10, paddingHorizontal: 14, borderRadius: 24 },
  secondary: { backgroundColor: "#fcfdf9", borderColor: "#a9b8af" },
  selected: { backgroundColor: "#dce6b8", borderColor: "#b0b990" },
  buttonText: { color: "#ffffff", fontSize: 14, textAlign: "center", fontWeight: "700" },
  secondaryText: { color: "#173439" },
  pressed: { opacity: 0.8 },
  disabled: { opacity: 0.55 },
  card: { padding: 16, borderWidth: 1, borderColor: "#cdd8d0", backgroundColor: "#fcfdf9", borderRadius: 14, gap: 12 },
  listItem: { padding: 16, minHeight: 60, borderWidth: 1, borderColor: "#cdd8d0",
    backgroundColor: "#fcfdf9", borderRadius: 14 },
  nav: { padding: 10, gap: 8, borderTopWidth: 1, borderColor: "#cdd8d0", backgroundColor: "#e7efe6", flexDirection: "row" },
  tab: { flex: 1 },
  notice: { color: "#59400f", backgroundColor: "#fff0cc", padding: 12, borderRadius: 12, lineHeight: 22 },
  error: { backgroundColor: "#fbe4e0", color: "#812b29" },
  provenance: { color: "#453b87", fontWeight: "700", lineHeight: 22 },
  camera: { aspectRatio: 3 / 4, overflow: "hidden", borderRadius: 14, backgroundColor: "#173439" },
  frame: { position: "absolute", left: "8%", right: "8%", top: "23%", bottom: "23%",
    borderWidth: 2, borderColor: "#eef4da", borderRadius: 10 },
  preview: { width: "100%", aspectRatio: 4 / 3, backgroundColor: "#173439", borderRadius: 14 },
  evidence: { width: "100%", position: "relative", overflow: "hidden", borderRadius: 14, backgroundColor: "#173439" },
  orientedPhoto: { width: "100%", height: "100%", position: "absolute", left: 0, top: 0 },
  box: { position: "absolute", borderWidth: 2, borderColor: "#e2e8fe" },
  boxIndex: { position: "absolute", top: 0, left: 0, backgroundColor: "#453b87", color: "#fff", paddingHorizontal: 4 },
});
