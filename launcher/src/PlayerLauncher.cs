using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace NZ26LanPlayer
{
    [DataContract]
    public sealed class PlayerSettings
    {
        [DataMember] public string ServerIPv4 = "127.0.0.1";
        [DataMember] public int RolePort = 55105;
        [DataMember] public int ZonePort = 55106;
        [DataMember] public int PanelPort = 55180;
        [DataMember] public string Account = "player1";
        [DataMember] public string Nickname = "";
        [DataMember] public string GameRoot = "";
    }

    internal static class Launcher
    {
        internal const string EntryHash = "CD75C6D3BE75DDED09822B2557C62653803CB49044BE23847DF5E6A1A6CAAB7B";
        internal static readonly string Root = GetRoot();
        internal static string GetRoot()
        {
            string dir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
            return String.Equals(Path.GetFileNameWithoutExtension(Assembly.GetExecutingAssembly().Location), "nz26-player-cli", StringComparison.OrdinalIgnoreCase) ? Directory.GetParent(dir).FullName : dir;
        }
        internal static string EntryPath { get { return Path.Combine(Root, "bin", "client-entry.exe"); } }
        internal static string ConfigPath { get { return Path.Combine(Root, "player.settings.json"); } }
        internal static PlayerSettings Load(string path)
        {
            if (!File.Exists(path)) return new PlayerSettings();
            using (FileStream stream = File.OpenRead(path))
                return (PlayerSettings)new DataContractJsonSerializer(typeof(PlayerSettings)).ReadObject(stream);
        }
        internal static void Save(PlayerSettings settings, string path)
        {
            string full = Path.GetFullPath(path);
            Directory.CreateDirectory(Path.GetDirectoryName(full));
            string temp = full + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                using (FileStream stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write))
                    new DataContractJsonSerializer(typeof(PlayerSettings)).WriteObject(stream, settings);
                if (File.Exists(full)) File.Replace(temp, full, null);
                else File.Move(temp, full);
            }
            finally { if (File.Exists(temp)) File.Delete(temp); }
        }
        internal static bool ValidIPv4(string value)
        {
            if (String.IsNullOrWhiteSpace(value) || !Regex.IsMatch(value, @"^\d{1,3}(\.\d{1,3}){3}$")) return false;
            IPAddress address;
            if (!IPAddress.TryParse(value, out address) || address.AddressFamily != AddressFamily.InterNetwork) return false;
            byte[] bytes = address.GetAddressBytes();
            return bytes[0] != 0 && bytes[0] < 224 && bytes[3] != 255;
        }
        internal static bool ValidPort(int value) { return value >= 1 && value <= 65535; }
        internal static bool ValidAccount(string value)
        {
            return !String.IsNullOrWhiteSpace(value) && Encoding.UTF8.GetByteCount(value) <= 64 && Regex.IsMatch(value, @"^[\p{L}\p{N}_\-.]+$");
        }
        internal static string NormalizeGameRoot(string value)
        {
            if (String.IsNullOrWhiteSpace(value)) throw new ArgumentException("请选择游戏目录。可选择包含 Client 的目录，或 Client 本身。");
            string path = Path.GetFullPath(value.Trim());
            if (File.Exists(Path.Combine(path, "Client", "Binaries", "Win64", "TGame.exe"))) path = Path.Combine(path, "Client");
            return path;
        }
        internal static void Validate(PlayerSettings settings, bool requireFiles)
        {
            if (settings == null) throw new ArgumentException("连接设置无效。");
            if (!ValidIPv4(settings.ServerIPv4)) throw new ArgumentException("请输入有效的主机 IPv4，例如 Radmin 的 26.x.x.x 地址。");
            if (!ValidPort(settings.RolePort) || !ValidPort(settings.ZonePort) || !ValidPort(settings.PanelPort)) throw new ArgumentException("端口必须在 1–65535 之间。");
            if (settings.RolePort == settings.ZonePort || settings.RolePort == settings.PanelPort || settings.ZonePort == settings.PanelPort) throw new ArgumentException("角色、区域和登录端口必须不同。");
            if (!ValidAccount(settings.Account)) throw new ArgumentException("账号需为 1–64 个 UTF-8 字节，只使用中文、字母、数字、下划线、点或短横线。");
            if (settings.Nickname == null) settings.Nickname = "";
            if (Encoding.UTF8.GetByteCount(settings.Nickname) > 31 || settings.Nickname.IndexOfAny(new char[] { '\r', '\n', '\0' }) >= 0) throw new ArgumentException("昵称最多 31 个 UTF-8 字节，不能含换行。");
            settings.GameRoot = NormalizeGameRoot(settings.GameRoot);
            if (requireFiles && !File.Exists(Path.Combine(settings.GameRoot, "Binaries", "Win64", "TGame.exe"))) throw new FileNotFoundException("所选目录中没有 Binaries\\Win64\\TGame.exe，请重新选择游戏目录。");
            if (requireFiles)
            {
                if (!File.Exists(EntryPath)) throw new FileNotFoundException("缺少 bin\\client-entry.exe，请重新解压完整工具包。");
                string hash;
                using (SHA256 sha = SHA256.Create())
                using (FileStream stream = File.OpenRead(EntryPath)) hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
                if (!String.Equals(hash, EntryHash, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("client-entry.exe 与本工具支持的版本不一致，请使用完整匹配的工具包。");
            }
        }
        internal static string Quote(string value)
        {
            StringBuilder result = new StringBuilder("\"");
            int slashes = 0;
            foreach (char ch in value)
            {
                if (ch == '\\') { slashes++; continue; }
                if (ch == '"') { result.Append('\\', slashes * 2 + 1); result.Append(ch); }
                else { result.Append('\\', slashes); result.Append(ch); }
                slashes = 0;
            }
            result.Append('\\', slashes * 2);
            return result.Append('"').ToString();
        }
        internal static string[] Arguments(PlayerSettings settings)
        {
            List<string> values = new List<string>(new string[] { "-server", settings.ServerIPv4, "-port", settings.RolePort.ToString(), "-panel", "http://" + settings.ServerIPv4 + ":" + settings.PanelPort, "-account", settings.Account, "-game-root", settings.GameRoot });
            if (!String.IsNullOrEmpty(settings.Nickname)) { values.Add("-nickname"); values.Add(settings.Nickname); }
            return values.ToArray();
        }
        internal static string ArgumentLine(PlayerSettings settings)
        {
            return String.Join(" ", Array.ConvertAll(Arguments(settings), Quote));
        }
        internal static string DryRun(PlayerSettings settings)
        {
            Validate(settings, true);
            return Quote(EntryPath) + " " + ArgumentLine(settings);
        }
        internal static bool Tcp(string host, int port)
        {
            using (TcpClient client = new TcpClient())
            {
                IAsyncResult pending = null;
                try
                {
                    pending = client.BeginConnect(host, port, null, null);
                    if (!pending.AsyncWaitHandle.WaitOne(1500)) return false;
                    client.EndConnect(pending);
                    return true;
                }
                catch (SocketException) { return false; }
                finally { if (pending != null) pending.AsyncWaitHandle.Close(); }
            }
        }
        internal static string Check(PlayerSettings settings)
        {
            Validate(settings, true);
            List<string> failed = new List<string>();
            if (!Tcp(settings.ServerIPv4, settings.RolePort)) failed.Add("角色 " + settings.RolePort);
            if (!Tcp(settings.ServerIPv4, settings.ZonePort)) failed.Add("区域 " + settings.ZonePort);
            if (!Tcp(settings.ServerIPv4, settings.PanelPort)) failed.Add("登录 " + settings.PanelPort);
            if (failed.Count > 0) throw new IOException("连接失败：" + String.Join("、", failed.ToArray()) + "。请确认主机已开服、双方位于同一局域网或 Radmin 网络，且主机允许这些端口。");
            return "三个 TCP 入口均可连接。对局 UDP、进图和多人同局仍需在游戏内验证。";
        }
        internal static Process Start(PlayerSettings settings)
        {
            Validate(settings, true);
            ProcessStartInfo info = new ProcessStartInfo(EntryPath, ArgumentLine(settings));
            info.WorkingDirectory = Root;
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            info.RedirectStandardOutput = true;
            info.RedirectStandardError = true;
            Process child = new Process();
            child.StartInfo = info;
            child.EnableRaisingEvents = true;
            return child;
        }
        internal static int SelfTest()
        {
            int count = 0;
            Action<bool, string> assert = delegate(bool ok, string name) { if (!ok) throw new Exception("FAIL " + name); count++; };
            assert(ValidIPv4("26.23.45.67"), "Radmin IPv4");
            assert(ValidIPv4("192.168.1.15"), "LAN IPv4");
            assert(ValidIPv4("127.0.0.1"), "loopback test");
            foreach (string bad in new string[] { "1", "127.1", "0.0.0.0", "224.0.0.1", "255.255.255.255", "26.1.2.999", "host & calc.exe", "26.1.2.3\n" }) assert(!ValidIPv4(bad), "reject invalid host");
            assert(!ValidPort(0) && !ValidPort(65536) && ValidPort(65535), "port boundaries");
            assert(ValidAccount("玩家_2") && !ValidAccount("-account other") && !ValidAccount(new String('a', 65)), "account identity");
            assert(Quote(@"C:\a b\") == "\"C:\\a b\\\\\"", "trailing slash quoting");
            assert(Quote("a\"b") == "\"a\\\"b\"", "embedded quote escaping");
            PlayerSettings sample = new PlayerSettings { Account = "测试_2", GameRoot = @"D:\Games\中文 空格\Client", Nickname = "名字 \"2\"" };
            string temp = Path.Combine(Path.GetTempPath(), "nz26-launcher-selftest-" + Guid.NewGuid().ToString("N") + ".json");
            try
            {
                Save(sample, temp);
                PlayerSettings restored = Load(temp);
                assert(restored.Account == sample.Account && restored.GameRoot == sample.GameRoot && restored.Nickname == sample.Nickname, "UTF8 JSON roundtrip");
                restored.Account = "next_player";
                Save(restored, temp);
                assert(Load(temp).Account == "next_player", "atomic config replacement");
            }
            finally { if (File.Exists(temp)) File.Delete(temp); }
            string[] args = Arguments(sample);
            assert(args.Length == 12 && args[9] == sample.GameRoot && args[11] == sample.Nickname, "argument boundaries");
            TcpListener listener = new TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            int port = ((IPEndPoint)listener.LocalEndpoint).Port;
            try { assert(Tcp("127.0.0.1", port), "TCP open listener"); }
            finally { listener.Stop(); }
            assert(!Tcp("127.0.0.1", port), "TCP closed listener");
            Console.WriteLine("PASS: " + count + " checks; no game or bundled executable launched.");
            return 0;
        }

        [STAThread]
        internal static int Main(string[] args)
        {
            try
            {
                if (args.Length == 0)
                {
                    Application.EnableVisualStyles();
                    Application.SetCompatibleTextRenderingDefault(false);
                    Application.Run(new PlayerForm());
                    return 0;
                }
                Console.OutputEncoding = new UTF8Encoding(false);
                string config = ConfigPath;
                string mode = null;
                for (int i = 0; i < args.Length; i++)
                {
                    if (args[i] == "--config" && i + 1 < args.Length) config = Path.GetFullPath(args[++i]);
                    else if (args[i] == "--dry-run" || args[i] == "--check" || args[i] == "--self-test" || args[i] == "--help")
                    {
                        if (mode != null) throw new ArgumentException("只可选择一种检查模式。");
                        mode = args[i];
                    }
                    else throw new ArgumentException("未知或缺少参数：" + args[i]);
                }
                if (mode == "--self-test") return SelfTest();
                if (mode == "--help") { Console.WriteLine("nz26-player-cli.exe --dry-run|--check|--self-test [--config <JSON路径>]\n--dry-run 仅检查文件和参数，不联网、不启动游戏。\n--check 只探测三个 TCP 入口，不启动游戏。\nGUI：双击 NZ26联机玩家端.exe。"); return 0; }
                if (mode == null) throw new ArgumentException("请使用 --dry-run、--check 或 --self-test。");
                if (!File.Exists(config)) throw new FileNotFoundException("找不到设置文件，请先在玩家端界面保存连接设置。", config);
                PlayerSettings settings = Load(config);
                Console.WriteLine(mode == "--dry-run" ? DryRun(settings) : Check(settings));
                return 0;
            }
            catch (Exception error) { Console.Error.WriteLine("[失败] " + error.Message); return 1; }
        }
    }

    internal sealed class PlayerForm : Form
    {
        readonly TextBox server = new TextBox();
        readonly TextBox account = new TextBox();
        readonly TextBox nickname = new TextBox();
        readonly TextBox game = new TextBox();
        readonly NumericUpDown role = Port();
        readonly NumericUpDown zone = Port();
        readonly NumericUpDown panel = Port();
        readonly TextBox status = new TextBox();
        readonly Button save = new Button();
        readonly Button check = new Button();
        readonly Button launch = new Button();
        Process active;
        internal PlayerForm()
        {
            Text = "NZ26 局域网玩家端 · PVE 联调版";
            Font = new Font("Microsoft YaHei UI", 10F);
            ClientSize = new Size(710, 620);
            MinimumSize = new Size(726, 659);
            StartPosition = FormStartPosition.CenterScreen;
            TableLayoutPanel grid = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(20), ColumnCount = 3, RowCount = 10 };
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 110));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 88));
            Label intro = new Label { Text = "主机先开服；队友填写同一主机的局域网或 Radmin IPv4，并使用各自账号。\n进入游戏后加入同一 PVE 房间。多人同局功能仍在验证中。", Dock = DockStyle.Fill, AutoSize = true };
            grid.Controls.Add(intro, 0, 0); grid.SetColumnSpan(intro, 3);
            Row(grid, "主机 IPv4", server, 1);
            Row(grid, "你的账号", account, 2);
            Row(grid, "昵称（可选）", nickname, 3);
            Row(grid, "游戏目录", game, 4);
            Button browse = new Button { Text = "选择…", Dock = DockStyle.Fill };
            grid.Controls.Add(browse, 2, 4);
            browse.Click += delegate { using (FolderBrowserDialog dialog = new FolderBrowserDialog { Description = "选择包含 Client 的游戏目录，或 Client 目录本身", SelectedPath = game.Text }) { if (dialog.ShowDialog(this) == DialogResult.OK) game.Text = dialog.SelectedPath; } };
            FlowLayoutPanel ports = new FlowLayoutPanel { Dock = DockStyle.Fill, AutoSize = true };
            ports.Controls.Add(new Label { Text = "角色", AutoSize = true, Margin = new Padding(0, 6, 3, 0) }); ports.Controls.Add(role);
            ports.Controls.Add(new Label { Text = "区域", AutoSize = true, Margin = new Padding(12, 6, 3, 0) }); ports.Controls.Add(zone);
            ports.Controls.Add(new Label { Text = "登录", AutoSize = true, Margin = new Padding(12, 6, 3, 0) }); ports.Controls.Add(panel);
            Row(grid, "主机端口", ports, 5); grid.SetColumnSpan(ports, 2);
            Label hint = new Label { Text = "每名玩家使用不同账号；账号名决定存档身份。\n“检查连接”仅验证登录入口，对局连接以实际进图和同局结果为准。", AutoSize = true, Dock = DockStyle.Fill, ForeColor = Color.DimGray };
            grid.Controls.Add(hint, 0, 6); grid.SetColumnSpan(hint, 3);
            FlowLayoutPanel buttons = new FlowLayoutPanel { Dock = DockStyle.Fill, AutoSize = true };
            save.Text = "保存设置"; check.Text = "检查连接"; launch.Text = "启动游戏";
            foreach (Button button in new Button[] { save, check, launch }) { button.Width = 125; button.Height = 36; buttons.Controls.Add(button); }
            grid.Controls.Add(buttons, 0, 7); grid.SetColumnSpan(buttons, 3);
            status.Multiline = true; status.ReadOnly = true; status.ScrollBars = ScrollBars.Vertical; status.Dock = DockStyle.Fill; status.BackColor = Color.White; status.WordWrap = true;
            grid.Controls.Add(status, 0, 8); grid.SetColumnSpan(status, 3);
            grid.RowStyles.Add(new RowStyle(SizeType.Absolute, 80));
            for (int i = 1; i <= 5; i++) grid.RowStyles.Add(new RowStyle(SizeType.Absolute, 42));
            grid.RowStyles.Add(new RowStyle(SizeType.Absolute, 63));
            grid.RowStyles.Add(new RowStyle(SizeType.Absolute, 48));
            grid.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
            Controls.Add(grid);
            try { Populate(Launcher.Load(Launcher.ConfigPath)); }
            catch (Exception error) { Populate(new PlayerSettings()); Append("设置读取失败：" + error.Message); }
            save.Click += delegate { Guard(delegate { PlayerSettings settings = Current(); Launcher.Validate(settings, true); Launcher.Save(settings, Launcher.ConfigPath); Append("已保存连接设置。"); }); };
            check.Click += async delegate { await CheckOrLaunch(false); };
            launch.Click += async delegate { await CheckOrLaunch(true); };
            FormClosing += delegate(object sender, FormClosingEventArgs e) { if (active != null && !active.HasExited) { MessageBox.Show(this, "游戏入口仍在运行。请先退出游戏，再关闭玩家端。", "游戏运行中", MessageBoxButtons.OK, MessageBoxIcon.Information); e.Cancel = true; } };
            Append("先填写主机地址、账号和游戏目录。需要主机已启动服务。");
        }
        static NumericUpDown Port() { return new NumericUpDown { Minimum = 1, Maximum = 65535, Width = 78 }; }
        static void Row(TableLayoutPanel grid, string label, Control control, int index)
        {
            grid.Controls.Add(new Label { Text = label, Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleLeft }, 0, index);
            control.Dock = DockStyle.Fill; control.Margin = new Padding(3, 6, 3, 6); grid.Controls.Add(control, 1, index);
        }
        void Populate(PlayerSettings settings)
        {
            server.Text = settings.ServerIPv4; account.Text = settings.Account; nickname.Text = settings.Nickname; game.Text = settings.GameRoot;
            role.Value = Launcher.ValidPort(settings.RolePort) ? settings.RolePort : 55105;
            zone.Value = Launcher.ValidPort(settings.ZonePort) ? settings.ZonePort : 55106;
            panel.Value = Launcher.ValidPort(settings.PanelPort) ? settings.PanelPort : 55180;
        }
        PlayerSettings Current() { return new PlayerSettings { ServerIPv4 = server.Text.Trim(), Account = account.Text.Trim(), Nickname = nickname.Text.Trim(), GameRoot = game.Text, RolePort = (int)role.Value, ZonePort = (int)zone.Value, PanelPort = (int)panel.Value }; }
        void Append(string text)
        {
            if (IsDisposed || Disposing) return;
            if (InvokeRequired) { try { BeginInvoke(new Action<string>(Append), text); } catch (InvalidOperationException) { } return; }
            if (status.TextLength > 60000) status.Clear();
            status.AppendText(text + Environment.NewLine);
        }
        void Guard(Action action) { try { action(); } catch (Exception error) { Append("失败：" + error.Message); } }
        void Busy(bool value) { save.Enabled = check.Enabled = launch.Enabled = !value; }
        async Task CheckOrLaunch(bool start)
        {
            Busy(true);
            try
            {
                PlayerSettings settings = Current();
                Launcher.Validate(settings, true);
                Append("正在检查连接…");
                Append(await Task.Run(delegate { return Launcher.Check(settings); }));
                if (start)
                {
                    Launcher.Save(settings, Launcher.ConfigPath);
                    Process child = Launcher.Start(settings);
                    child.OutputDataReceived += delegate(object sender, DataReceivedEventArgs e) { if (e.Data != null) Append(e.Data); };
                    child.ErrorDataReceived += delegate(object sender, DataReceivedEventArgs e) { if (e.Data != null) Append(e.Data); };
                    child.Exited += delegate
                    {
                        int code = child.ExitCode;
                        Append(code == 0 ? "游戏入口已退出。" : "游戏入口退出，代码 " + code + "。请检查主机状态及账号是否被其他玩家使用。");
                        if (!IsDisposed) try { BeginInvoke(new Action(delegate { active = null; Busy(false); child.Dispose(); })); } catch (InvalidOperationException) { }
                    };
                    if (!child.Start()) throw new IOException("无法启动游戏入口。");
                    active = child;
                    child.BeginOutputReadLine(); child.BeginErrorReadLine();
                    Append("游戏入口已启动；请在游戏中加入主机的 PVE 房间。");
                    return;
                }
            }
            catch (Exception error) { Append("失败：" + error.Message); }
            Busy(false);
        }
    }
}
