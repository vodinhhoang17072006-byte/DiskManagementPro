import wx
import os
import wmi
import subprocess
import ctypes
import sys
import win32gui
import win32con

class DiskManagementFrame(wx.Frame):
    def __init__(self):
        super().__init__(parent=None, title="DiskManagementPro", size=(550, 1000)) # Tăng chiều cao một chút để đủ chỗ cho nút mới
        
        if not self.is_admin():
            wx.MessageBox("Please run this application as Administrator!", "Error", wx.OK | wx.ICON_ERROR)
            sys.exit()

        self.wmi_obj = wmi.WMI()
        self.init_ui()
        self.refresh_drives()
        self.setup_hotkeys()
        
        self.handle = self.GetHandle()
        self.old_proc = win32gui.SetWindowLong(self.handle, win32con.GWL_WNDPROC, self.MyWndProc)
        
        self.Centre()

    def is_admin(self):
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False

    def get_real_volume_label(self, drive_letter):
        try:
            path = drive_letter if drive_letter.endswith("\\") else drive_letter + "\\"
            volumeNameBuffer = ctypes.create_unicode_buffer(1024)
            ctypes.windll.kernel32.GetVolumeInformationW(
                ctypes.c_wchar_p(path), volumeNameBuffer, ctypes.sizeof(volumeNameBuffer),
                None, None, None, None, 0
            )
            return volumeNameBuffer.value if volumeNameBuffer.value else "Local Disk"
        except:
            return "Local Disk"

    def init_ui(self):
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        lbl_drive_sel = wx.StaticText(panel, label="Drive Selection:") 
        self.cb_drives = wx.ComboBox(panel, style=wx.CB_READONLY)
        vbox.Add(lbl_drive_sel, 0, wx.LEFT | wx.RIGHT | wx.TOP, 15)
        vbox.Add(self.cb_drives, 0, wx.ALL | wx.EXPAND, 15)

        grid = wx.FlexGridSizer(2, 3, 10, 10)
        lbl_size = wx.StaticText(panel, label="Target Size (GB):")
        self.in_size = wx.TextCtrl(panel, value="10")
        lbl_letter = wx.StaticText(panel, label="Letter / New Label:")
        self.in_letter = wx.TextCtrl(panel, value="G")
        lbl_label = wx.StaticText(panel, label="Volume Label:")
        self.in_label = wx.TextCtrl(panel, value="New Volume")

        grid.AddMany([lbl_size, lbl_letter, lbl_label, 
                      self.in_size, self.in_letter, self.in_label])
        vbox.Add(grid, 0, wx.ALL | wx.EXPAND, 15)

        self.btn_check = wx.Button(panel, label="CHECK DISK INFO (Ctrl+I)")
        vbox.Add(self.btn_check, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 15)
        
        self.btn_health = wx.Button(panel, label="CHECK DISK HEALTH & TEMP (Ctrl+H)")
        vbox.Add(self.btn_health, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 15)

        hbox_main = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_split = wx.Button(panel, label="SHRINK VOLUME (Ctrl+S)")
        self.btn_merge = wx.Button(panel, label="EXTEND VOLUME (Ctrl+E)")
        hbox_main.Add(self.btn_split, 1, wx.RIGHT, 5)
        hbox_main.Add(self.btn_merge, 1, wx.LEFT, 5)
        vbox.Add(hbox_main, 0, wx.ALL | wx.EXPAND, 15)

        hbox_utility = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_change_letter = wx.Button(panel, label="CHANGE LETTER (Ctrl+L)")
        self.btn_rename = wx.Button(panel, label="RENAME VOLUME (Ctrl+R)")
        hbox_utility.Add(self.btn_change_letter, 1, wx.RIGHT, 5)
        hbox_utility.Add(self.btn_rename, 1, wx.LEFT, 5)
        vbox.Add(hbox_utility, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 15)

        vbox.Add(wx.StaticLine(panel), 0, wx.ALL | wx.EXPAND, 15)

        self.btn_format = wx.Button(panel, label="FORMAT VOLUME (Ctrl+W)")
        self.btn_format.SetForegroundColour(wx.Colour(200, 100, 0))
        vbox.Add(self.btn_format, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 15)

        hbox_fs = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_fat32 = wx.Button(panel, label="CONVERT TO FAT32 (Ctrl+F)")
        self.btn_ntfs = wx.Button(panel, label="CONVERT TO NTFS (Ctrl+N)")
        hbox_fs.Add(self.btn_fat32, 1, wx.RIGHT, 5)
        hbox_fs.Add(self.btn_ntfs, 1, wx.LEFT, 5)
        vbox.Add(hbox_fs, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 15)

        hbox_style = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_mbr = wx.Button(panel, label="CONVERT TO MBR (Ctrl+M)")
        self.btn_gpt = wx.Button(panel, label="CONVERT TO GPT (Ctrl+G)")
        hbox_style.Add(self.btn_mbr, 1, wx.RIGHT, 5)
        hbox_style.Add(self.btn_gpt, 1, wx.LEFT, 5)
        vbox.Add(hbox_style, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 15)

        hbox_type = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_basic = wx.Button(panel, label="CONVERT TO BASIC (Ctrl+B)")
        self.btn_dynamic = wx.Button(panel, label="CONVERT TO DYNAMIC (Ctrl+D)")
        hbox_type.Add(self.btn_basic, 1, wx.RIGHT, 5)
        hbox_type.Add(self.btn_dynamic, 1, wx.LEFT, 5)
        vbox.Add(hbox_type, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 15)

        # --- NEW TRIM SECTION ---
        vbox.Add(wx.StaticText(panel, label="SSD TRIM Optimization:"), 0, wx.LEFT, 15)
        hbox_trim = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_trim_query = wx.Button(panel, label="CHECK TRIM (Ctrl+Q)")
        self.btn_trim_on = wx.Button(panel, label="ENABLE TRIM (Ctrl+T)")
        self.btn_trim_off = wx.Button(panel, label="DISABLE TRIM (Ctrl+K)")
        hbox_trim.Add(self.btn_trim_query, 1, wx.RIGHT, 5)
        hbox_trim.Add(self.btn_trim_on, 1, wx.RIGHT, 5)
        hbox_trim.Add(self.btn_trim_off, 1, wx.LEFT, 0)
        vbox.Add(hbox_trim, 0, wx.ALL | wx.EXPAND, 15)
        # ------------------------

        self.btn_delete = wx.Button(panel, label="DELETE VOLUME (Delete Key)")
        self.btn_delete.SetForegroundColour(wx.RED)
        vbox.Add(self.btn_delete, 0, wx.ALL | wx.EXPAND, 15)

        vbox.AddStretchSpacer()

        hbox_bottom = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_refresh = wx.Button(panel, label="Refresh List (F5)")
        self.btn_exit = wx.Button(panel, label="Close (Esc)")
        hbox_bottom.Add(self.btn_refresh, 1, wx.RIGHT, 5)
        hbox_bottom.Add(self.btn_exit, 1, wx.LEFT, 5)
        vbox.Add(hbox_bottom, 0, wx.ALL | wx.EXPAND, 15)

        # Event Bindings
        self.btn_format.Bind(wx.EVT_BUTTON, self.on_format_volume)
        self.btn_check.Bind(wx.EVT_BUTTON, self.on_run_analysis)
        self.btn_health.Bind(wx.EVT_BUTTON, self.on_check_health)
        self.btn_split.Bind(wx.EVT_BUTTON, self.on_split)
        self.btn_merge.Bind(wx.EVT_BUTTON, self.on_extend)
        self.btn_change_letter.Bind(wx.EVT_BUTTON, self.on_change_letter)
        self.btn_rename.Bind(wx.EVT_BUTTON, self.on_rename)
        self.btn_delete.Bind(wx.EVT_BUTTON, self.on_delete)
        self.btn_refresh.Bind(wx.EVT_BUTTON, lambda e: self.refresh_drives())
        self.btn_exit.Bind(wx.EVT_BUTTON, lambda e: self.Close())
        
        self.btn_fat32.Bind(wx.EVT_BUTTON, lambda e: self.on_convert_fs("FAT32"))
        self.btn_ntfs.Bind(wx.EVT_BUTTON, lambda e: self.on_convert_fs("NTFS"))
        self.btn_mbr.Bind(wx.EVT_BUTTON, lambda e: self.on_convert_style("MBR"))
        self.btn_gpt.Bind(wx.EVT_BUTTON, lambda e: self.on_convert_style("GPT"))
        self.btn_basic.Bind(wx.EVT_BUTTON, lambda e: self.on_convert_type("BASIC"))
        self.btn_dynamic.Bind(wx.EVT_BUTTON, lambda e: self.on_convert_type("DYNAMIC"))

        # New Trim Bindings
        self.btn_trim_query.Bind(wx.EVT_BUTTON, lambda e: self.on_manage_trim("query"))
        self.btn_trim_on.Bind(wx.EVT_BUTTON, lambda e: self.on_manage_trim("set0"))
        self.btn_trim_off.Bind(wx.EVT_BUTTON, lambda e: self.on_manage_trim("set1"))

        panel.SetSizer(vbox)

    def MyWndProc(self, hWnd, msg, wParam, lParam):
        if msg == 0x0219: # WM_DEVICECHANGE
            wx.CallAfter(self.refresh_drives)
        return win32gui.CallWindowProc(self.old_proc, hWnd, msg, wParam, lParam)

    def setup_hotkeys(self):
        entries = [
            (wx.ACCEL_CTRL, ord('W'), self.btn_format.GetId()),
            (wx.ACCEL_CTRL, ord('I'), self.btn_check.GetId()),
            (wx.ACCEL_CTRL, ord('H'), self.btn_health.GetId()),
            (wx.ACCEL_CTRL, ord('S'), self.btn_split.GetId()),
            (wx.ACCEL_CTRL, ord('E'), self.btn_merge.GetId()),
            (wx.ACCEL_CTRL, ord('L'), self.btn_change_letter.GetId()),
            (wx.ACCEL_CTRL, ord('R'), self.btn_rename.GetId()),
            (wx.ACCEL_CTRL, ord('F'), self.btn_fat32.GetId()),
            (wx.ACCEL_CTRL, ord('N'), self.btn_ntfs.GetId()),
            (wx.ACCEL_CTRL, ord('M'), self.btn_mbr.GetId()),
            (wx.ACCEL_CTRL, ord('G'), self.btn_gpt.GetId()),
            (wx.ACCEL_CTRL, ord('B'), self.btn_basic.GetId()),
            (wx.ACCEL_CTRL, ord('D'), self.btn_dynamic.GetId()),
            
            # New Trim Hotkeys
            (wx.ACCEL_CTRL, ord('Q'), self.btn_trim_query.GetId()),
            (wx.ACCEL_CTRL, ord('T'), self.btn_trim_on.GetId()),
            (wx.ACCEL_CTRL, ord('K'), self.btn_trim_off.GetId()),
            
            (wx.ACCEL_NORMAL, wx.WXK_F5, self.btn_refresh.GetId()),
            (wx.ACCEL_NORMAL, wx.WXK_DELETE, self.btn_delete.GetId()),
            (wx.ACCEL_NORMAL, wx.WXK_ESCAPE, self.btn_exit.GetId())
        ]
        self.SetAcceleratorTable(wx.AcceleratorTable(entries))
    def on_format_volume(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        letter = sel[:1]
        label = self.in_label.GetValue().strip() or "New Volume"
        
        dlg = wx.MessageDialog(None, 
            f"Are you sure you want to FORMAT drive {letter}:?\n"
            f"All data will be permanently deleted!", 
            "Format Warning", wx.YES_NO | wx.ICON_WARNING)
        
        if dlg.ShowModal() == wx.ID_YES:
            cmd = f"select volume {letter}\nformat quick label=\"{label}\""
            self.execute_diskpart(cmd)

    def refresh_drives(self): 
        current_selection = self.cb_drives.GetStringSelection()
        self.cb_drives.Clear()
        try:
            for disk in self.wmi_obj.Win32_LogicalDisk():
                label = self.get_real_volume_label(disk.DeviceID)
                size_gb = round(int(disk.Size) / (1024**3), 1) if disk.Size else 0
                entry = f"{disk.DeviceID} ({label}) [{size_gb} GB]"
                self.cb_drives.Append(entry)
            
            if self.cb_drives.GetCount() > 0:
                index = self.cb_drives.FindString(current_selection)
                self.cb_drives.SetSelection(index if index != wx.NOT_FOUND else 0)
        except:
            self.cb_drives.Append("No drives detected")

    def get_hardware_info(self, drive_letter):
        try:
            logical_disk = self.wmi_obj.Win32_LogicalDisk(DeviceID=drive_letter)[0]
            for partition in logical_disk.associators("Win32_LogicalDiskToPartition"):
                for disk in partition.associators("Win32_DiskDriveToDiskPartition"):
                    bus_type = disk.InterfaceType
                    caption = disk.Caption.lower()
                    is_ssd = any(x in caption for x in ["ssd", "nvme", "flash"])
                    media_type = "SSD (Solid State Drive)" if is_ssd else "HDD (Hard Disk Drive)"
                    if "nvme" in caption: bus_type = "NVMe"
                    elif "usb" in caption or disk.PNPDeviceID.startswith("USB"): bus_type = "USB"
                    return bus_type, media_type, disk.Caption, disk.Index
            return "Unknown", "Unknown", "Unknown", None
        except:
            return "N/A", "N/A", "N/A", None

    def on_manage_trim(self, action):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        letter = sel[:2]
        _, media_type, _, _ = self.get_hardware_info(letter)
        
        # Kiểm tra nếu là HDD thì cảnh báo
        if "HDD" in media_type:
            msg = "Warning: This drive is an HDD. TRIM is only effective for SSDs. Do you still want to proceed?"
            if wx.MessageBox(msg, "Device Type Warning", wx.YES_NO | wx.ICON_WARNING) == wx.NO:
                return

        cmds = {
            "query": "fsutil behavior query DisableDeleteNotify",
            "set0": "fsutil behavior set DisableDeleteNotify 0",
            "set1": "fsutil behavior set DisableDeleteNotify 1"
        }
        
        try:
            res = subprocess.run(cmds[action], capture_output=True, text=True, shell=True, creationflags=0x08000000)
            wx.MessageBox(res.stdout, "TRIM Status", wx.OK | wx.ICON_INFORMATION)
        except Exception as e:
            wx.MessageBox(str(e), "Error", wx.OK | wx.ICON_ERROR)

    def on_convert_fs(self, fs_type):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        l = sel[:1]
        if wx.MessageBox(f"Format {l}: to {fs_type}? Data will be lost!", "Warning", wx.YES_NO) == wx.ID_YES:
            self.execute_diskpart(f"select volume {l}\nformat quick fs={fs_type.lower()} label=\"{self.in_label.GetValue()}\"")

    def on_convert_style(self, style):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        _, _, _, idx = self.get_hardware_info(sel[:2])
        if idx is None: return
        if wx.MessageBox(f"Convert Disk {idx} to {style}?\nWarning: Disk must be empty!", "Confirm", wx.YES_NO) == wx.ID_YES:
            self.execute_diskpart(f"select disk {idx}\nconvert {style.lower()}")

    def on_convert_type(self, target):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        _, _, _, idx = self.get_hardware_info(sel[:2])
        if idx is None: return
        self.execute_diskpart(f"select disk {idx}\nconvert {target.lower()}")

    def on_run_analysis(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        letter = sel[:2]
        bus, m_type, model, _ = self.get_hardware_info(letter)
        try:
            for disk in self.wmi_obj.Win32_LogicalDisk(DeviceID=letter):
                total = int(disk.Size)
                free = int(disk.FreeSpace)
                used = total - free
                total_gb = round(total / (1024**3), 2)
                free_gb = round(free / (1024**3), 2)
                used_gb = round(used / (1024**3), 2)
                used_percent = round((used / total) * 100, 1)
                info = (f"Drive: {letter}\nModel: {model}\nType: {m_type}\nInterface: {bus}\n"
                        f"---------------------------\nTotal Capacity: {total_gb} GB\n"
                        f"Used Space: {used_gb} GB ({used_percent}%)\nFree Space: {free_gb} GB")
            wx.MessageBox(info, f"Analysis - {letter}", wx.OK | wx.ICON_INFORMATION)
        except:
            wx.MessageBox("Error reading drive info.", "Error", wx.OK | wx.ICON_ERROR)

    def on_check_health(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        letter = sel[:2]
        _, _, _, disk_index = self.get_hardware_info(letter)
        try:
            health_status = "Good"
            temp_str = "N/A"
            w_wmi = wmi.WMI(namespace="root\\wmi")
            try:
                smart_status = w_wmi.MSStorageDriver_FailurePredictStatus()
                if disk_index is not None and disk_index < len(smart_status):
                    if smart_status[disk_index].PredictFailure: health_status = "Caution"
            except:
                for d in self.wmi_obj.Win32_DiskDrive():
                    if d.Status != "OK": health_status = "Caution"
            try:
                smart_data = w_wmi.MSStorageDriver_ATAPISmartData()
                if disk_index is not None and disk_index < len(smart_data):
                    vendor_data = smart_data[disk_index].VendorSpecific
                    for i in range(2, len(vendor_data) - 12, 12):
                        attr_id = vendor_data[i]
                        if attr_id in [194, 190]:
                            current_temp = vendor_data[i+5]
                            if 0 < current_temp < 100:
                                temp_str = f"{current_temp}°C"
                                break
            except: pass
            icon = wx.ICON_WARNING if health_status != "Good" else wx.ICON_INFORMATION
            wx.MessageBox(f"Health: {health_status}\nTemperature: {temp_str}", f"Disk Health #{disk_index}", wx.OK | icon)
        except Exception as e:
            wx.MessageBox(f"Error: {str(e)}", "Error", wx.OK | wx.ICON_ERROR)

    def execute_diskpart(self, script):
        temp_file = os.path.join(os.environ['TEMP'], "dp_script.txt")
        try:
            with open(temp_file, "w") as f: f.write(script)
            res = subprocess.run(["diskpart", "/s", temp_file], capture_output=True, text=True, creationflags=0x08000000)
            if os.path.exists(temp_file): os.remove(temp_file)
            if res.returncode == 0:
                wx.MessageBox("Success!", "Notification", wx.OK | wx.ICON_INFORMATION)
            else:
                wx.MessageBox(f"Error:\n{res.stdout}", "Error", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(str(e), "Error", wx.OK | wx.ICON_ERROR)
        self.refresh_drives()

    def on_rename(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        letter = sel[:1]
        label = self.in_label.GetValue().strip()
        if not label: return
        try:
            subprocess.run(f'label {letter}: {label}', shell=True, check=True, creationflags=0x08000000)
            self.refresh_drives()
        except: pass

    def on_change_letter(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        old = sel[:1]
        new = self.in_letter.GetValue().strip().upper()
        if len(new) != 1: return
        self.execute_diskpart(f"select volume {old}\nassign letter={new}")

    def on_split(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        l, s, n_l, lbl = sel[:1], self.in_size.GetValue(), self.in_letter.GetValue(), self.in_label.GetValue()
        cmd = f"select volume {l}\nshrink desired={int(s)*1024}\ncreate partition primary\nformat quick fs=ntfs label=\"{lbl}\"\nassign letter={n_l}"
        self.execute_diskpart(cmd)

    def on_extend(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        l, s = sel[:1], self.in_size.GetValue()
        self.execute_diskpart(f"select volume {l}\nextend size={int(s)*1024}")

    def on_delete(self, event):
        sel = self.cb_drives.GetStringSelection()
        if not sel: return
        letter = sel[:1]
        dlg = wx.MessageDialog(None, f"Confirm DELETE volume {letter}? All data will be lost!", "System Warning", wx.YES_NO | wx.ICON_WARNING)
        if dlg.ShowModal() == wx.ID_YES:
            cmd = f"select volume {letter}\ndelete volume override"
            self.execute_diskpart(cmd)

if __name__ == "__main__":
    app = wx.App()
    DiskManagementFrame().Show()
    app.MainLoop()