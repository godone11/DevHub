"""
DevHub - Intelligent Project Manager
Your personal dashboard for all projects
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
import subprocess
import platform
from pathlib import Path
from datetime import datetime
import threading

class Project:
    """Represents a single project"""
    def __init__(self, name, path, category="Other", description="", language="", icon="📁", favorited=False, launch_file=""):
        self.name = name
        self.path = Path(path)
        self.category = category
        self.description = description
        self.language = language
        self.icon = icon
        self.favorited = favorited
        self.launch_file = launch_file  # Specific file to launch
        self.last_opened = None
    
    def to_dict(self):
        return {
            'name': self.name,
            'path': str(self.path),
            'category': self.category,
            'description': self.description,
            'language': self.language,
            'icon': self.icon,
            'favorited': self.favorited,
            'launch_file': self.launch_file,
            'last_opened': self.last_opened
        }
    
    @classmethod
    def from_dict(cls, data):
        proj = cls(
            data['name'],
            data['path'],
            data.get('category', 'Other'),
            data.get('description', ''),
            data.get('language', ''),
            data.get('icon', '📁'),
            data.get('favorited', False),
            data.get('launch_file', '')
        )
        proj.last_opened = data.get('last_opened')
        return proj
    
    def get_stats(self):
        """Get project statistics"""
        try:
            if not self.path.exists():
                return "Path not found"
            
            # Count files
            files = list(self.path.rglob('*'))
            file_count = len([f for f in files if f.is_file()])
            
            # Get last modified
            try:
                last_modified = max(f.stat().st_mtime for f in files if f.is_file())
                last_modified_str = datetime.fromtimestamp(last_modified).strftime('%Y-%m-%d')
            except:
                last_modified_str = "Unknown"
            
            # Count lines of code (simple version)
            code_extensions = {'.py', '.js', '.jsx', '.ts', '.tsx', '.java', '.cpp', '.c', '.cs', '.go', '.rs'}
            total_lines = 0
            try:
                for f in files:
                    if f.is_file() and f.suffix in code_extensions:
                        try:
                            with open(f, 'r', encoding='utf-8', errors='ignore') as file:
                                total_lines += len(file.readlines())
                        except:
                            pass
            except:
                pass
            
            return f"{file_count} files • {total_lines} lines • Modified: {last_modified_str}"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def detect_language(self):
        """Auto-detect project language"""
        if not self.path.exists():
            return "Unknown"
        
        # Check for common project files
        files = list(self.path.glob('*'))
        file_names = [f.name for f in files]
        
        if 'requirements.txt' in file_names or 'setup.py' in file_names:
            return 'Python'
        elif 'package.json' in file_names:
            return 'JavaScript/Node'
        elif 'Cargo.toml' in file_names:
            return 'Rust'
        elif 'go.mod' in file_names:
            return 'Go'
        elif 'pom.xml' in file_names or 'build.gradle' in file_names:
            return 'Java'
        elif any(f.suffix == '.csproj' for f in files):
            return 'C#'
        elif any(f.suffix == '.sln' for f in files):
            return 'C#/C++'
        
        # Check file extensions
        extensions = [f.suffix for f in self.path.rglob('*') if f.is_file()]
        if '.py' in extensions:
            return 'Python'
        elif '.js' in extensions or '.jsx' in extensions:
            return 'JavaScript'
        elif '.ts' in extensions or '.tsx' in extensions:
            return 'TypeScript'
        elif '.java' in extensions:
            return 'Java'
        elif '.cpp' in extensions or '.c' in extensions:
            return 'C/C++'
        elif '.rs' in extensions:
            return 'Rust'
        elif '.go' in extensions:
            return 'Go'
        
        return 'Other'
    
    def get_icon(self):
        """Get appropriate icon based on language"""
        icons = {
            'Python': '🐍',
            'JavaScript': '🟨',
            'JavaScript/Node': '🟩',
            'TypeScript': '🔷',
            'Rust': '🦀',
            'Go': '🐹',
            'Java': '☕',
            'C#': '💎',
            'C/C++': '⚙️',
            'C#/C++': '⚙️',
            'Web': '🌐',
            'Game': '🎮',
            'AI': '🤖',
            'Tool': '🔧'
        }
        return icons.get(self.language, self.icon)


class ProjectCard(tk.Frame):
    """Visual card for a project"""
    def __init__(self, parent, project, on_launch, on_edit, on_delete, on_favorite):
        super().__init__(parent, relief="raised", borderwidth=1)
        self.project = project
        self.on_launch = on_launch
        self.on_edit = on_edit
        self.on_delete = on_delete
        self.on_favorite = on_favorite
        
        self.config(bg='white', padx=10, pady=10)
        
        # Header
        header = tk.Frame(self, bg='white')
        header.pack(fill="x", pady=(0, 5))
        
        # Icon + Name
        icon_name = tk.Frame(header, bg='white')
        icon_name.pack(side="left", fill="x", expand=True)
        
        icon_label = tk.Label(icon_name, text=project.get_icon(), font=('Arial', 24), bg='white')
        icon_label.pack(side="left", padx=(0, 10))
        
        name_label = tk.Label(icon_name, text=project.name, font=('Arial', 12, 'bold'), bg='white', anchor='w')
        name_label.pack(side="left", fill="x", expand=True)
        
        # Favorite star
        star = "⭐" if project.favorited else "☆"
        fav_btn = tk.Button(header, text=star, font=('Arial', 14), bg='white', 
                           relief="flat", cursor="hand2", command=self.toggle_favorite)
        fav_btn.pack(side="right")
        self.fav_btn = fav_btn
        
        # Category badge
        category_label = tk.Label(self, text=project.category, font=('Arial', 9), 
                                 bg='#e0e0e0', fg='#333', padx=8, pady=2)
        category_label.pack(anchor="w", pady=(0, 5))
        
        # Description
        if project.description:
            desc_label = tk.Label(self, text=project.description, font=('Arial', 9), 
                                bg='white', fg='#666', wraplength=250, justify="left")
            desc_label.pack(anchor="w", pady=(0, 5))
        
        # Language
        lang_label = tk.Label(self, text=f"Language: {project.language}", 
                            font=('Arial', 9), bg='white', fg='#666')
        lang_label.pack(anchor="w", pady=(0, 5))
        
        # Stats
        stats_label = tk.Label(self, text="Loading stats...", font=('Arial', 8), 
                             bg='white', fg='#999', wraplength=250, justify="left")
        stats_label.pack(anchor="w", pady=(0, 10))
        self.stats_label = stats_label
        
        # Load stats in background
        threading.Thread(target=self.load_stats, daemon=True).start()
        
        # Action buttons
        btn_frame = tk.Frame(self, bg='white')
        btn_frame.pack(fill="x")
        
        launch_btn = tk.Button(btn_frame, text="▶ Launch", bg='#4CAF50', fg='white', 
                              font=('Arial', 9, 'bold'), relief="flat", cursor="hand2",
                              command=lambda: self.on_launch(project))
        launch_btn.pack(side="left", padx=(0, 5), ipadx=10, ipady=3)
        
        folder_btn = tk.Button(btn_frame, text="📁", font=('Arial', 10), relief="flat", 
                              cursor="hand2", command=self.open_folder)
        folder_btn.pack(side="left", padx=2)
        
        edit_btn = tk.Button(btn_frame, text="✏️", font=('Arial', 10), relief="flat", 
                           cursor="hand2", command=lambda: self.on_edit(project))
        edit_btn.pack(side="left", padx=2)
        
        delete_btn = tk.Button(btn_frame, text="🗑️", font=('Arial', 10), relief="flat", 
                              cursor="hand2", command=lambda: self.on_delete(project))
        delete_btn.pack(side="left", padx=2)
    
    def load_stats(self):
        """Load project stats in background"""
        stats = self.project.get_stats()
        self.stats_label.config(text=stats)
    
    def toggle_favorite(self):
        """Toggle favorite status"""
        self.project.favorited = not self.project.favorited
        self.on_favorite(self.project)
        star = "⭐" if self.project.favorited else "☆"
        self.fav_btn.config(text=star)
    
    def open_folder(self):
        """Open project folder in file explorer"""
        try:
            if platform.system() == 'Windows':
                os.startfile(self.project.path)
            elif platform.system() == 'Darwin':
                subprocess.run(['open', str(self.project.path)])
            else:
                subprocess.run(['xdg-open', str(self.project.path)])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open folder: {e}")


class DevHub(tk.Tk):
    """Main DevHub application"""
    def __init__(self):
        super().__init__()
        
        self.title("DevHub - Project Manager")
        self.geometry("1000x700")
        
        self.projects = []
        self.config_file = Path("devhub_config.json")
        self.load_projects()
        
        self.create_ui()
        self.refresh_project_list()
    
    def create_ui(self):
        """Create the main UI"""
        # Top bar
        top_bar = tk.Frame(self, bg='#2c3e50', height=60)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)
        
        title = tk.Label(top_bar, text="🚀 DevHub", font=('Arial', 18, 'bold'), 
                        bg='#2c3e50', fg='white')
        title.pack(side="left", padx=20, pady=15)
        
        # Search bar
        search_frame = tk.Frame(top_bar, bg='#2c3e50')
        search_frame.pack(side="left", padx=20, fill="x", expand=True)
        
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.refresh_project_list())
        
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
                               font=('Arial', 11), width=40)
        search_entry.pack(side="left", ipady=5)
        
        tk.Label(search_frame, text="🔍", font=('Arial', 14), bg='#2c3e50').pack(side="left", padx=(5, 0))
        
        # Add project button
        add_btn = tk.Button(top_bar, text="➕ Add Project", font=('Arial', 10, 'bold'), 
                           bg='#27ae60', fg='white', relief="flat", cursor="hand2",
                           command=self.add_project_dialog)
        add_btn.pack(side="right", padx=20, ipadx=15, ipady=8)
        
        # Auto-scan button
        scan_btn = tk.Button(top_bar, text="🔍 Auto-Scan", font=('Arial', 10), 
                            bg='#3498db', fg='white', relief="flat", cursor="hand2",
                            command=self.auto_scan_dialog)
        scan_btn.pack(side="right", padx=5, ipadx=10, ipady=8)
        
        # Main content area
        content = tk.Frame(self, bg='#ecf0f1')
        content.pack(fill="both", expand=True)
        
        # Sidebar
        sidebar = tk.Frame(content, bg='#34495e', width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        tk.Label(sidebar, text="Categories", font=('Arial', 12, 'bold'), 
                bg='#34495e', fg='white', pady=15).pack()
        
        self.category_var = tk.StringVar(value="All")
        categories = ["All", "Favorites", "Python", "JavaScript", "Games", "AI", "Tools", "Web", "Other"]
        
        for cat in categories:
            btn = tk.Radiobutton(sidebar, text=cat, variable=self.category_var, value=cat,
                                bg='#34495e', fg='white', selectcolor='#2c3e50',
                                font=('Arial', 10), anchor='w', padx=20, pady=8,
                                command=self.refresh_project_list, indicatoron=0,
                                cursor="hand2", relief="flat")
            btn.pack(fill="x")
        
        # Sort options
        tk.Label(sidebar, text="Sort By", font=('Arial', 12, 'bold'), 
                bg='#34495e', fg='white', pady=15).pack(pady=(20, 0))
        
        self.sort_var = tk.StringVar(value="name")
        sorts = [("Name", "name"), ("Recent", "recent"), ("Category", "category")]
        
        for label, value in sorts:
            btn = tk.Radiobutton(sidebar, text=label, variable=self.sort_var, value=value,
                                bg='#34495e', fg='white', selectcolor='#2c3e50',
                                font=('Arial', 10), anchor='w', padx=20, pady=8,
                                command=self.refresh_project_list, indicatoron=0,
                                cursor="hand2", relief="flat")
            btn.pack(fill="x")
        
        # Project grid area
        grid_frame = tk.Frame(content, bg='#ecf0f1')
        grid_frame.pack(side="left", fill="both", expand=True)
        
        # Scrollable canvas
        canvas = tk.Canvas(grid_frame, bg='#ecf0f1', highlightthickness=0)
        scrollbar = tk.Scrollbar(grid_frame, orient="vertical", command=canvas.yview)
        
        self.scrollable_frame = tk.Frame(canvas, bg='#ecf0f1')
        self.scrollable_frame.bind("<Configure>", 
                                   lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Mouse wheel scrolling
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
    
    def refresh_project_list(self):
        """Refresh the project display"""
        # Clear existing cards
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        # Filter projects
        filtered = self.filter_projects()
        
        # Sort projects
        sorted_projects = self.sort_projects(filtered)
        
        if not sorted_projects:
            no_proj = tk.Label(self.scrollable_frame, 
                             text="No projects found\nClick '➕ Add Project' to get started", 
                             font=('Arial', 14), bg='#ecf0f1', fg='#7f8c8d', pady=50)
            no_proj.pack()
            return
        
        # Create grid of cards (3 columns)
        row_frame = None
        for i, project in enumerate(sorted_projects):
            if i % 3 == 0:
                row_frame = tk.Frame(self.scrollable_frame, bg='#ecf0f1')
                row_frame.pack(fill="x", padx=20, pady=10)
            
            card = ProjectCard(row_frame, project, 
                             self.launch_project, 
                             self.edit_project,
                             self.delete_project,
                             self.toggle_favorite)
            card.pack(side="left", padx=10, ipadx=10, ipady=10)
    
    def filter_projects(self):
        """Filter projects based on search and category"""
        filtered = self.projects[:]
        
        # Category filter
        category = self.category_var.get()
        if category == "Favorites":
            filtered = [p for p in filtered if p.favorited]
        elif category != "All":
            filtered = [p for p in filtered if p.category == category or p.language == category]
        
        # Search filter (fuzzy search)
        search = self.search_var.get().lower()
        if search:
            filtered = [p for p in filtered if 
                       search in p.name.lower() or 
                       search in p.description.lower() or
                       search in p.language.lower() or
                       search in p.category.lower()]
        
        return filtered
    
    def sort_projects(self, projects):
        """Sort projects"""
        sort_by = self.sort_var.get()
        
        if sort_by == "name":
            return sorted(projects, key=lambda p: p.name.lower())
        elif sort_by == "recent":
            return sorted(projects, key=lambda p: p.last_opened or "", reverse=True)
        elif sort_by == "category":
            return sorted(projects, key=lambda p: (p.category, p.name.lower()))
        
        return projects
    
    def launch_project(self, project):
        """Launch a project"""
        project.last_opened = datetime.now().isoformat()
        self.save_projects()
        
        if not project.path.exists():
            messagebox.showerror("Error", "Project path not found!")
            return
        
        # If specific launch file is set, use that
        if project.launch_file:
            launch_path = project.path / project.launch_file
            if launch_path.exists():
                try:
                    if launch_path.suffix == '.py':
                        subprocess.Popen(['python', str(launch_path)], cwd=str(project.path))
                        messagebox.showinfo("Launched", f"Started {project.name}!")
                        return
                    elif launch_path.suffix in ['.html', '.js']:
                        if platform.system() == 'Windows':
                            os.startfile(launch_path)
                        else:
                            subprocess.run(['open', str(launch_path)])
                        return
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to launch: {e}")
                    return
            else:
                messagebox.showwarning("Warning", f"Launch file '{project.launch_file}' not found. Trying auto-detect...")
        
        # Try to detect and launch main file
        main_files = ['main.py', 'app.py', 'index.html', 'index.js', 'server.js', 
                     'snake_ultimate.py', 'devhub.py', 'macro_app.py', 'macro_app_pro.py']
        
        launched = False
        for main_file in main_files:
            main_path = project.path / main_file
            if main_path.exists():
                try:
                    if main_path.suffix == '.py':
                        subprocess.Popen(['python', str(main_path)], cwd=str(project.path))
                        messagebox.showinfo("Launched", f"Started {project.name}!")
                        launched = True
                        break
                    elif main_path.suffix in ['.html', '.js']:
                        if platform.system() == 'Windows':
                            os.startfile(main_path)
                        else:
                            subprocess.run(['open', str(main_path)])
                        launched = True
                        break
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to launch: {e}")
                    return
        
        if not launched:
            # Just open the folder
            try:
                if platform.system() == 'Windows':
                    os.startfile(project.path)
                elif platform.system() == 'Darwin':
                    subprocess.run(['open', str(project.path)])
                else:
                    subprocess.run(['xdg-open', str(project.path)])
                messagebox.showinfo("Opened", f"Opened {project.name} folder")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open: {e}")
    
    def add_project_dialog(self):
        """Show dialog to add new project"""
        dialog = tk.Toplevel(self)
        dialog.title("Add Project")
        dialog.geometry("500x400")
        dialog.transient(self)
        dialog.grab_set()
        
        # Name
        tk.Label(dialog, text="Project Name:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(20, 5))
        name_entry = tk.Entry(dialog, font=('Arial', 11), width=40)
        name_entry.pack(padx=20)
        
        # Path
        tk.Label(dialog, text="Project Path:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(10, 5))
        path_frame = tk.Frame(dialog)
        path_frame.pack(padx=20, fill="x")
        
        path_entry = tk.Entry(path_frame, font=('Arial', 11))
        path_entry.pack(side="left", fill="x", expand=True)
        
        def browse():
            folder = filedialog.askdirectory()
            if folder:
                path_entry.delete(0, tk.END)
                path_entry.insert(0, folder)
                # Auto-fill name if empty
                if not name_entry.get():
                    name_entry.insert(0, Path(folder).name)
        
        browse_btn = tk.Button(path_frame, text="Browse", command=browse)
        browse_btn.pack(side="right", padx=(5, 0))
        
        # Description
        tk.Label(dialog, text="Description:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(10, 5))
        desc_entry = tk.Entry(dialog, font=('Arial', 11), width=40)
        desc_entry.pack(padx=20)
        
        # Category
        tk.Label(dialog, text="Category:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(10, 5))
        category_combo = ttk.Combobox(dialog, values=["Python", "JavaScript", "Games", "AI", "Tools", "Web", "Other"],
                                     font=('Arial', 11), width=38)
        category_combo.set("Other")
        category_combo.pack(padx=20)
        
        def save_project():
            name = name_entry.get().strip()
            path = path_entry.get().strip()
            
            if not name or not path:
                messagebox.showwarning("Missing Info", "Please fill in name and path")
                return
            
            if not Path(path).exists():
                messagebox.showerror("Invalid Path", "Project path does not exist")
                return
            
            project = Project(
                name=name,
                path=path,
                category=category_combo.get(),
                description=desc_entry.get().strip()
            )
            
            # Auto-detect language
            project.language = project.detect_language()
            
            self.projects.append(project)
            self.save_projects()
            self.refresh_project_list()
            
            dialog.destroy()
            messagebox.showinfo("Success", f"Added {name}!")
        
        # Buttons
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=30)
        
        save_btn = tk.Button(btn_frame, text="Add Project", bg='#27ae60', fg='white',
                           font=('Arial', 10, 'bold'), command=save_project, 
                           cursor="hand2", padx=20, pady=8)
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = tk.Button(btn_frame, text="Cancel", command=dialog.destroy,
                             font=('Arial', 10), padx=20, pady=8)
        cancel_btn.pack(side="left", padx=5)
    
    def edit_project(self, project):
        """Edit project details"""
        dialog = tk.Toplevel(self)
        dialog.title(f"Edit {project.name}")
        dialog.geometry("500x400")
        dialog.transient(self)
        dialog.grab_set()
        
        # Name
        tk.Label(dialog, text="Project Name:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(20, 5))
        name_entry = tk.Entry(dialog, font=('Arial', 11), width=40)
        name_entry.insert(0, project.name)
        name_entry.pack(padx=20)
        
        # Description
        tk.Label(dialog, text="Description:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(10, 5))
        desc_entry = tk.Entry(dialog, font=('Arial', 11), width=40)
        desc_entry.insert(0, project.description)
        desc_entry.pack(padx=20)
        
        # Category
        tk.Label(dialog, text="Category:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(10, 5))
        category_combo = ttk.Combobox(dialog, values=["Python", "JavaScript", "Games", "AI", "Tools", "Web", "Other"],
                                     font=('Arial', 11), width=38)
        category_combo.set(project.category)
        category_combo.pack(padx=20)
        
        # Language
        tk.Label(dialog, text="Language:", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(10, 5))
        lang_entry = tk.Entry(dialog, font=('Arial', 11), width=40)
        lang_entry.insert(0, project.language)
        lang_entry.pack(padx=20)
        
        # Launch file
        tk.Label(dialog, text="Launch File (optional):", font=('Arial', 10)).pack(anchor="w", padx=20, pady=(10, 5))
        launch_entry = tk.Entry(dialog, font=('Arial', 11), width=40)
        launch_entry.insert(0, project.launch_file)
        launch_entry.pack(padx=20)
        tk.Label(dialog, text="e.g., macro_app_pro.py or snake_ultimate.py", 
                font=('Arial', 8), fg='gray').pack(anchor="w", padx=20)
        
        def save_changes():
            project.name = name_entry.get().strip()
            project.description = desc_entry.get().strip()
            project.category = category_combo.get()
            project.language = lang_entry.get().strip()
            project.launch_file = launch_entry.get().strip()
            
            self.save_projects()
            self.refresh_project_list()
            dialog.destroy()
            messagebox.showinfo("Success", "Project updated!")
        
        # Buttons
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=30)
        
        save_btn = tk.Button(btn_frame, text="Save Changes", bg='#27ae60', fg='white',
                           font=('Arial', 10, 'bold'), command=save_changes, 
                           cursor="hand2", padx=20, pady=8)
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = tk.Button(btn_frame, text="Cancel", command=dialog.destroy,
                             font=('Arial', 10), padx=20, pady=8)
        cancel_btn.pack(side="left", padx=5)
    
    def delete_project(self, project):
        """Delete a project"""
        if messagebox.askyesno("Confirm Delete", 
                              f"Remove {project.name} from DevHub?\n\n(Files will NOT be deleted)"):
            self.projects.remove(project)
            self.save_projects()
            self.refresh_project_list()
    
    def toggle_favorite(self, project):
        """Toggle project favorite status"""
        self.save_projects()
    
    def auto_scan_dialog(self):
        """Scan a directory for projects"""
        folder = filedialog.askdirectory(title="Select folder to scan for projects")
        if not folder:
            return
        
        # Show progress
        progress = tk.Toplevel(self)
        progress.title("Scanning...")
        progress.geometry("400x150")
        progress.transient(self)
        
        tk.Label(progress, text="Scanning for projects...", font=('Arial', 12)).pack(pady=20)
        progress_label = tk.Label(progress, text="", font=('Arial', 10), fg='#666')
        progress_label.pack()
        
        found_projects = []
        
        def scan():
            folder_path = Path(folder)
            
            # Project indicators
            indicators = {
                'requirements.txt': 'Python',
                'setup.py': 'Python',
                'package.json': 'JavaScript/Node',
                'Cargo.toml': 'Rust',
                'go.mod': 'Go',
                'pom.xml': 'Java',
                'build.gradle': 'Java',
            }
            
            # Scan immediate subdirectories
            for subfolder in folder_path.iterdir():
                if subfolder.is_dir() and not subfolder.name.startswith('.'):
                    progress_label.config(text=f"Checking {subfolder.name}...")
                    
                    # Check if it looks like a project
                    files = list(subfolder.glob('*'))
                    file_names = [f.name for f in files]
                    
                    for indicator, language in indicators.items():
                        if indicator in file_names:
                            # Check if already added
                            if not any(p.path == subfolder for p in self.projects):
                                proj = Project(
                                    name=subfolder.name,
                                    path=str(subfolder),
                                    language=language,
                                    category=self.suggest_category(language)
                                )
                                found_projects.append(proj)
                            break
            
            progress.destroy()
            
            if found_projects:
                messagebox.showinfo("Scan Complete", 
                                  f"Found {len(found_projects)} new projects!")
                self.projects.extend(found_projects)
                self.save_projects()
                self.refresh_project_list()
            else:
                messagebox.showinfo("Scan Complete", "No new projects found")
        
        threading.Thread(target=scan, daemon=True).start()
    
    def suggest_category(self, language):
        """Suggest category based on language"""
        mapping = {
            'Python': 'Python',
            'JavaScript/Node': 'JavaScript',
            'JavaScript': 'JavaScript',
            'TypeScript': 'JavaScript',
        }
        return mapping.get(language, 'Other')
    
    def save_projects(self):
        """Save projects to config file"""
        data = [p.to_dict() for p in self.projects]
        with open(self.config_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_projects(self):
        """Load projects from config file"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                    self.projects = [Project.from_dict(p) for p in data]
            except Exception as e:
                print(f"Failed to load config: {e}")
                self.projects = []
        else:
            self.projects = []


if __name__ == "__main__":
    app = DevHub()
    app.mainloop()

