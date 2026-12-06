// Compares the numbers in built definitions with the game's own allowed ranges (its [Range] attributes). The game, loading a
// definition, quietly changes one outside them (a 0 where it wants more than 0 becomes 1: the Tesla Gun's recoil)
// and the SDK's builder says nothing. Also each particle effect a [LoopedParticleEffect] slot names: the game refuses to load
// worlds with the mod when it loops where the slot wants it to play once, or the other way (the L.A.S.E.R drill's contact
// effect). And each particle effect's timing as the game's ParticleEffectDefinitionValidation adds it up (in
// single precision): no emitter or light may run past the effect's end, or no world with the mod opens (the L.A.S.E.R drill's
// cut: 0.08 + 1.07 came to 1.1500001 in a 1.15 s effect). Run by tools/check_values.py.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.Json;

internal class StartupHook
{
    const BindingFlags ALL = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;
    static readonly Dictionary<string, Type> Types = new();
    static readonly HashSet<string> Unknown = new();
    static int _numbers, _ranged;
    static readonly List<string> Found = new();
    static readonly Dictionary<string, bool> Looping = new();                 // (each effect the mod has: does it loop)
    static readonly Dictionary<string, List<string>> Sets = new();            // (each effect set: its effects)
    static readonly List<(string where, string effect, bool wanted)> Slots = new();
    static readonly List<string> Empty = new();                                // ([NotEmpty] members written empty)
    static readonly Dictionary<string, (int count, string example)> Validators = new();   // (CHECK_VALIDATORS=1: the game's rules met)
    static readonly List<(string file, JsonElement body)> Effects = new();     // (each particle effect the mod has)
    static readonly Dictionary<string, float> LightEnds = new();               // (each particle light: when it ends at the latest)
    static readonly List<string> Timing = new();                               // (effects breaking the game's timing rules)

    public static void Initialize()
    {
        string game = Environment.GetEnvironmentVariable("CHECK_GAME2");
        string[] roots = Environment.GetEnvironmentVariable("CHECK_ROOTS").Split('|', StringSplitOptions.RemoveEmptyEntries);
        AppDomain.CurrentDomain.AssemblyResolve += (_, a) =>
        {
            string f = Path.Combine(game, new AssemblyName(a.Name).Name + ".dll");
            return File.Exists(f) ? Assembly.LoadFrom(f) : null;
        };
        foreach (string dll in Directory.GetFiles(game, "*.dll").Where(f => Path.GetFileName(f).StartsWith("Game2") || Path.GetFileName(f).StartsWith("VRage")))
        {
            Type[] ts;
            try { ts = Assembly.LoadFrom(dll).GetTypes(); }
            catch (ReflectionTypeLoadException e) { ts = e.Types.Where(t => t != null).ToArray(); }
            catch { continue; }
            foreach (Type t in ts)
                if (t.FullName != null) Types.TryAdd(t.FullName, t);
        }
        int files = 0;
        foreach (string root in roots)
            foreach (string f in Directory.GetFiles(root, "*.def", SearchOption.AllDirectories))
            {
                files++;
                string shown = Path.GetFileName(Path.GetDirectoryName(root.TrimEnd('/', '\\'))) + "/" + Path.GetRelativePath(root, f).Replace('\\', '/');
                try
                {
                    using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(f), new JsonDocumentOptions { AllowTrailingCommas = true, CommentHandling = JsonCommentHandling.Skip });
                    Walk(null, doc.RootElement, shown, "");
                }
                catch (JsonException e) { Console.WriteLine("CHECK unreadable " + f + ": " + e.Message); }
            }
        int checkedSlots = 0, wrong = 0;
        foreach ((string where, string effect, bool wanted) in Slots)
            foreach (string e in Sets.TryGetValue(effect, out List<string> set) ? set : new List<string> { effect })
            {
                if (!Looping.TryGetValue(e, out bool loops)) continue;   // (the game's own: its rules hold)
                checkedSlots++;
                if (loops == wanted) continue;
                wrong++;
                Console.WriteLine($"CHECK {where}: effect {e} {(loops ? "loops" : "plays once")}, the game wants it {(wanted ? "looping" : "played once")}: "
                                  + "worlds with the mod won't load");
            }
        foreach ((string file, JsonElement fx) in Effects) Times(file, fx);
        foreach (string s in Found) Console.WriteLine("CHECK " + s);
        foreach (string s in Empty) Console.WriteLine("CHECK " + s + " is empty, the game wants something there: worlds with the mod won't load");
        foreach (string s in Timing) Console.WriteLine("CHECK " + s + ": worlds with the mod won't load");
        if (Environment.GetEnvironmentVariable("CHECK_VALIDATORS") == "1")
            foreach (var (name, (count, example)) in Validators.OrderBy(v => v.Key))
                Console.WriteLine($"CHECK_RULE {name} x{count} e.g. {example}");
        Console.WriteLine($"CHECK_DONE {files} definitions, {_numbers} numbers, {_ranged} with a range, {Found.Count} outside it; "
                          + $"{checkedSlots} effect slots, {wrong} looping wrongly; {Empty.Count} empty where they mustn't be; "
                          + $"{Effects.Count} effects, {Timing.Count} timed wrongly"
                          + (Unknown.Count > 0 ? $"; types not found: {string.Join(", ", Unknown.Take(8))}" : ""));
        Environment.Exit(Found.Count > 0 || wrong > 0 || Empty.Count > 0 || Timing.Count > 0 ? 3 : 0);
    }

    static float? N(JsonElement e, string name) =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(name, out JsonElement x) && x.ValueKind == JsonValueKind.Number ? x.GetSingle() : null;

    static string R(float f) => f.ToString("R", CultureInfo.InvariantCulture);

    static void Times(string file, JsonElement fx)   // (as ParticleEffectDefinitionValidation, all in float)
    {
        float? duration = N(fx, "EffectDuration"), far = N(fx, "EffectMaxDistance");
        if (duration is float d0 && !(d0 > 0f)) Timing.Add($"{file} EffectDuration = {R(d0)}, the game wants more than 0");
        if (far is float f0 && !(f0 > 0f)) Timing.Add($"{file} EffectMaxDistance = {R(f0)}, the game wants more than 0");
        float emitters = 0f, lights = 0f;
        if (fx.TryGetProperty("ParticleEmitters", out JsonElement list) && list.ValueKind == JsonValueKind.Array)
            foreach (JsonElement entry in list.EnumerateArray())
            {
                if (!(entry.TryGetProperty("Value", out JsonElement v) && v.ValueKind == JsonValueKind.Object && v.TryGetProperty("Parameters", out JsonElement p))) continue;
                float? start = N(p, "EmitterStartTime"), life = N(p, "EmitterLifeTime"), scale = N(p, "GlobalScaleFactor");
                emitters = MathF.Max(emitters, (start ?? 0f) + (life ?? 0f));
                string which = Text(v, "Definition") ?? "?";
                if (start is float s && !(s >= 0f)) Timing.Add($"{file} emitter {which} starts at {R(s)} s, the game wants 0 or more");
                if (life is float l && !(l > 0f)) Timing.Add($"{file} emitter {which} runs {R(l)} s, the game wants more than 0");
                if (scale is float g && !(g > 0f)) Timing.Add($"{file} emitter {which} GlobalScaleFactor = {R(g)}, the game wants more than 0");
            }
        foreach (string light in Guids(fx.TryGetProperty("ParticleLight", out JsonElement pl) ? pl : default))
            if (LightEnds.TryGetValue(light, out float end)) lights = MathF.Max(lights, end);
        if (duration is float d && !(d >= emitters))
            Timing.Add($"{file} emitters run to {R(emitters)} s (start + life, added in single precision), past the effect's {R(d)} s");
        if (duration is float d2 && !(d2 >= lights))
            Timing.Add($"{file} lights run to {R(lights)} s, past the effect's {R(d2)} s");
    }

    static Type Find(string name)
    {
        int colon = name.IndexOf(':');
        string full = (colon >= 0 ? name[(colon + 1)..] : name).Trim();
        if (Types.TryGetValue(full, out Type t)) return t;
        if (!full.Contains('<') && !full.Contains('`')) Unknown.Add(full);
        return null;
    }

    static MemberInfo Member(Type type, string name)
    {
        for (Type t = type; t != null; t = t.BaseType)
        {
            MemberInfo m = (MemberInfo)t.GetField(name, ALL) ?? t.GetProperty(name, ALL);
            if (m != null) return m;
        }
        return null;
    }

    static Type TypeOf(MemberInfo m) => m is FieldInfo f ? f.FieldType : ((PropertyInfo)m).PropertyType;

    static Type Element(Type t)
    {
        if (t == null) return null;
        if (t.IsArray) return t.GetElementType();
        return t.IsGenericType ? t.GetGenericArguments().Last() : null;
    }

    static void Walk(Type type, JsonElement e, string file, string path)
    {
        if (e.ValueKind == JsonValueKind.Array)
        {
            int i = 0;
            foreach (JsonElement x in e.EnumerateArray()) Walk(Element(type), x, file, path + "[" + i++ + "]");
            return;
        }
        if (e.ValueKind != JsonValueKind.Object) return;
        if (e.TryGetProperty("$Type", out JsonElement tn) && tn.ValueKind == JsonValueKind.String)
        {
            type = Find(tn.GetString());
            if (e.TryGetProperty("$Value", out JsonElement body) && body.ValueKind == JsonValueKind.Object && Text(body, "Guid") is string guid)
            {
                if (tn.GetString().EndsWith(".ParticleEffectDefinitionObjectBuilder") && body.TryGetProperty("IsLooping", out JsonElement lp)
                    && lp.ValueKind is JsonValueKind.True or JsonValueKind.False)
                    Looping[guid] = lp.GetBoolean();
                if (tn.GetString().EndsWith(".ParticleEffectSetDefinitionObjectBuilder"))
                    Sets[guid] = Guids(body.TryGetProperty("Effects", out JsonElement fx) ? fx : default).Where(g => g != guid).ToList();
                if (tn.GetString().EndsWith(".ParticleEffectDefinitionObjectBuilder")) Effects.Add((file, body.Clone()));
                if (tn.GetString().EndsWith(".ParticleLightDefinitionObjectBuilder"))   // (added in the game's order)
                    LightEnds[guid] = (N(body, "StartTime") ?? 0f) + (N(body, "StartTimeVariance") ?? 0f) + (N(body, "LifeTime") ?? 0f)
                                      + (N(body, "LifeTimeVariance") ?? 0f);
            }
        }
        if (e.TryGetProperty("$Value", out JsonElement val))   // (a definition's body, or a dictionary's entry)
        {
            Walk(type, val, file, path);
            return;
        }
        if (type != null && type.Name == "PartialDefinitionDiff")   // (an override: its changes, by the type they change)
        {
            Type of = e.TryGetProperty("DefinitionType", out JsonElement dt) ? Find(dt.GetString() + "ObjectBuilder") ?? Find(dt.GetString()) : null;
            if (e.TryGetProperty("Manipulator", out JsonElement man)) Walk(of, man, file, path);
            return;
        }
        if (type != null) type = Nullable.GetUnderlyingType(type) ?? type;
        foreach (JsonProperty p in e.EnumerateObject())
        {
            MemberInfo m = type == null ? null : Member(type, p.Name);
            if (m != null) Slot(m, p, file, path + "/" + p.Name);
            if (p.Value.ValueKind == JsonValueKind.Number)
            {
                _numbers++;
                if (m != null) Check(m, type, e, p, file, path + "/" + p.Name);
            }
            else Walk(m != null ? TypeOf(m) : p.Name == "Value" ? type : null, p.Value, file, path + "/" + p.Name);
        }
    }

    static string Text(JsonElement e, string name) =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(name, out JsonElement x) && x.ValueKind == JsonValueKind.String ? x.GetString().Replace("{G}", "") : null;

    static IEnumerable<string> Guids(JsonElement e)   // (every id written anywhere in it)
    {
        if (e.ValueKind == JsonValueKind.String && Guid.TryParse(e.GetString().Replace("{G}", ""), out _)) yield return e.GetString().Replace("{G}", "");
        else if (e.ValueKind == JsonValueKind.Array) { foreach (JsonElement x in e.EnumerateArray()) foreach (string g in Guids(x)) yield return g; }
        else if (e.ValueKind == JsonValueKind.Object) foreach (JsonProperty x in e.EnumerateObject()) foreach (string g in Guids(x.Value)) yield return g;
    }

    static void Slot(MemberInfo m, JsonProperty p, string file, string path)   // (a [LoopedParticleEffect] slot: its effect's id)
    {
        object[] attrs;
        try { attrs = m.GetCustomAttributes(true); }
        catch { return; }
        foreach (object a in attrs)
        {
            for (Type b = a.GetType(); b != null; b = b.BaseType)
                if (b.Name == "ValidationAttribute")
                {
                    string key = a.GetType().Name + " on " + m.DeclaringType?.Name + "." + m.Name;
                    Validators[key] = Validators.TryGetValue(key, out var v) ? (v.count + 1, v.example) : (1, file + " " + path);
                    break;
                }
            if (a.GetType().Name == "NotEmptyAttribute")
            {
                JsonElement v = p.Value;
                bool empty = v.ValueKind switch
                {
                    JsonValueKind.String => v.GetString().Replace("{G}", "").Trim() is "" or "00000000-0000-0000-0000-000000000000",
                    JsonValueKind.Array => v.GetArrayLength() == 0,
                    JsonValueKind.Object => !v.TryGetProperty("$DeltaEncoded", out _) && !v.EnumerateObject().Any(),   // (an override's delta: its result counts)
                    JsonValueKind.Null => true,
                    _ => false,
                };
                if (empty) Empty.Add(file + " " + path);
            }
            if (a.GetType().Name != "LoopedParticleEffectAttribute") continue;
            FieldInfo wants = a.GetType().GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).FirstOrDefault(f => f.FieldType == typeof(bool));
            string effect = p.Value.ValueKind == JsonValueKind.String ? p.Value.GetString().Replace("{G}", "") : Text(p.Value, "ParticleEffect");
            if (wants != null && effect != null) Slots.Add((file + " " + path, effect, (bool)wants.GetValue(a)));
        }
    }

    static void Check(MemberInfo m, Type type, JsonElement owner, JsonProperty p, string file, string path)
    {
        object[] attrs;
        try { attrs = m.GetCustomAttributes(true); }
        catch { return; }
        foreach (object a in attrs)
        {
            Type at = a.GetType(), b = at;
            while (b != null && !(b.IsGenericType && b.Name.StartsWith("BaseRangeAttribute"))) b = b.BaseType;
            if (b == null) continue;
            _ranged++;
            double v = p.Value.GetDouble();
            double? Limit(string value, string identifier)
            {
                if (at.GetProperty(identifier).GetValue(a) is string id)
                {
                    if (owner.TryGetProperty(id, out JsonElement x) && x.ValueKind == JsonValueKind.Number) return x.GetDouble();
                    MemberInfo lm = Member(type, id);   // (not written: its default)
                    try
                    {
                        object o = Activator.CreateInstance(type, true);
                        return Convert.ToDouble(lm is FieldInfo f ? f.GetValue(o) : ((PropertyInfo)lm).GetValue(o), CultureInfo.InvariantCulture);
                    }
                    catch { return null; }
                }
                object n = at.GetProperty(value).GetValue(a);
                return n == null ? 0 : Convert.ToDouble(n, CultureInfo.InvariantCulture);
            }
            double? min = Limit("Min", "MinIdentifier"), max = Limit("Max", "MaxIdentifier");
            if (min == null || max == null) continue;
            string mode = at.GetProperty("RangeMode").GetValue(a).ToString();
            bool low = mode.StartsWith("In") ? v >= min : v > min, high = mode.EndsWith("In") ? v <= max : v < max;
            if (low && high) continue;
            string becomes = (mode == "InIn" || (mode == "ExIn" && v > max) || (mode == "InEx" && v < min)) && min <= max
                ? Math.Clamp(v, min.Value, max.Value).ToString("R", CultureInfo.InvariantCulture)   // (as its BaseRangeAttribute.TryClamp)
                : (min.Value + 1).ToString("R", CultureInfo.InvariantCulture);
            Found.Add($"{file} {path} = {v.ToString("R", CultureInfo.InvariantCulture)}, allowed {(mode.StartsWith("In") ? "[" : "(")}{min}, {max}{(mode.EndsWith("In") ? "]" : ")")}: the game makes it {becomes}");
        }
    }
}
