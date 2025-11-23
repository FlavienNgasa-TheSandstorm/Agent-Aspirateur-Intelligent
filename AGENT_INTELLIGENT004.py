import pygame
import time
import random
import math
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Tuple

# Initialisation de Pygame
pygame.init()

# ==================== CONSTANTS & DESIGN SYSTEM ====================
class Colors:
    PRIMARY = (41, 128, 185)
    SECONDARY = (52, 152, 219)
    ACCENT = (230, 126, 34)
    SUCCESS = (46, 204, 113)
    DANGER = (231, 76, 60)
    WARNING = (241, 196, 15)
    DARK = (44, 62, 80)
    LIGHT = (236, 240, 241)
    BACKGROUND = (248, 249, 250)
    SURFACE = (255, 255, 255)
    SHADOW = (220, 220, 220)
    BUTTON_NORMAL = (52, 152, 219)
    BUTTON_HOVER = (41, 128, 185)
    BUTTON_ACTIVE = (21, 67, 96)
    WOOD = (160, 120, 80)
    CARPET_A = (180, 150, 100)
    CARPET_B = (100, 150, 180)
    WALL = (240, 240, 240)
    TRASH = (80, 80, 80)
    PLANT = (60, 180, 75)
    STATION = (60, 80, 110)
    CHARGING = (255, 215, 0)
    STATION_INTERIOR = (50, 70, 90)

class RoomState(Enum):
    CLEAN = "clean"
    DIRTY = "dirty"
    CLEANING = "cleaning"
    EMPTYING = "emptying"

class AgentState(Enum):
    IDLE = "idle"
    MOVING = "moving"
    CLEANING = "cleaning"
    EXITING = "exiting"
    EMPTYING = "emptying"
    RESTING = "resting"
    PATROLLING = "patrolling"
    ENTERING_STATION = "entering_station"

@dataclass
class DirtParticle:
    x: int
    y: int
    size: int
    type: str
    creation_time: float
    cleaned: bool = False

@dataclass
class Button:
    rect: pygame.Rect
    text: str
    action: str
    hovered: bool = False
    active: bool = False

@dataclass
class Door:
    rect: pygame.Rect
    is_open: bool
    room_id: str

@dataclass
class TrashBin:
    rect: pygame.Rect
    room_id: str
    fill_level: int
    capacity: int

@dataclass
class Station:
    rect: pygame.Rect
    interior_rect: pygame.Rect
    charging: bool
    last_patrol_time: float
    door_open: bool

# ==================== CORE LOGIC ====================
class SmartEnvironment:
    def __init__(self):
        self.rooms = {
            "A": {"state": RoomState.CLEAN, "dirt_particles": [], "cleanliness": 100},
            "B": {"state": RoomState.CLEAN, "dirt_particles": [], "cleanliness": 100}
        }
        self.agent_position = "station"
        self.last_dirt_time = time.time()
        self.dirt_interval = 30
        self.performance_stats = {
            "total_cleaned": 0,
            "time_working": 0,
            "efficiency": 100,
            "movements": 0,
            "trash_emptied": 0,
            "patrols_completed": 0
        }
        # Portes des chambres
        self.doors = {
            "A": Door(pygame.Rect(340, 150, 10, 60), False, "A"),
            "B": Door(pygame.Rect(450, 150, 10, 60), False, "B")
        }
        # Poubelles dans chaque chambre
        self.trash_bins = {
            "A": TrashBin(pygame.Rect(280, 180, 30, 40), "A", 0, 10),
            "B": TrashBin(pygame.Rect(480, 180, 30, 40), "B", 0, 10)
        }
        # Station de repos
        self.station = Station(
            rect=pygame.Rect(365, 270, 70, 60),
            interior_rect=pygame.Rect(375, 280, 50, 40),
            charging=False,
            last_patrol_time=time.time(),
            door_open=False
        )
    
    def add_dirt_particles(self):
        """Ajoute des particules de saleté réalistes"""
        current_time = time.time()
        if current_time - self.last_dirt_time > self.dirt_interval:
            for room_id in ["A", "B"]:
                for _ in range(random.randint(3, 6)):
                    x = random.randint(80, 300) if room_id == "A" else random.randint(480, 700)
                    y = random.randint(80, 200)
                    particle = DirtParticle(
                        x=x, y=y,
                        size=random.randint(4, 10),
                        type=random.choice(["dust", "food", "mud"]),
                        creation_time=current_time
                    )
                    self.rooms[room_id]["dirt_particles"].append(particle)
                    self.rooms[room_id]["cleanliness"] = max(0, self.rooms[room_id]["cleanliness"] - 2)
                    self.rooms[room_id]["state"] = RoomState.DIRTY
            
            self.last_dirt_time = current_time
            return True
        return False
    
    def is_everything_clean(self):
        """Vérifie si toutes les pièces sont propres"""
        return (len([p for p in self.rooms["A"]["dirt_particles"] if not p.cleaned]) == 0 and
                len([p for p in self.rooms["B"]["dirt_particles"] if not p.cleaned]) == 0)
    
    def should_patrol(self):
        """Vérifie si une patrouille est nécessaire (toutes les 20 secondes)"""
        return time.time() - self.station.last_patrol_time > 20

class IntelligentVacuumAgent:
    def __init__(self, environment: SmartEnvironment):
        self.env = environment
        self.state = AgentState.RESTING
        self.current_particle_target = None
        self.position = [400, 300]
        self.target_position = [400, 300]
        self.speed = 2.0
        self.cleaning_progress = 0
        self.current_room = "station"
        self.exit_progress = 0
        self.emptying_progress = 0
        self.resting_progress = 0
        self.entering_progress = 0
        self.target_room = None
        self.collected_dirt = 0
        self.max_capacity = 5
        self.patrol_room = "A"
        self.is_in_station_interior = True
        
    def find_dirtiest_room(self):
        """Trouve la pièce la plus sale"""
        room_a_dirt = len([p for p in self.env.rooms["A"]["dirt_particles"] if not p.cleaned])
        room_b_dirt = len([p for p in self.env.rooms["B"]["dirt_particles"] if not p.cleaned])
        
        if room_a_dirt > room_b_dirt:
            return "A"
        elif room_b_dirt > room_a_dirt:
            return "B"
        else:
            return None
    
    def find_nearest_particle(self, room_id: str):
        """Trouve la particule de saleté la plus proche dans la pièce"""
        room = self.env.rooms[room_id]
        uncleaned_particles = [p for p in room["dirt_particles"] if not p.cleaned]
        
        if not uncleaned_particles:
            return None
        
        nearest_particle = min(uncleaned_particles, 
                             key=lambda p: math.sqrt((p.x - self.position[0])**2 + (p.y - self.position[1])**2))
        return nearest_particle
    
    def is_near_door(self, door: Door):
        """Vérifie si l'agent est près de la porte"""
        distance = math.sqrt((self.position[0] - door.rect.centerx)**2 + 
                           (self.position[1] - door.rect.centery)**2)
        return distance < 40
    
    def is_near_trash_bin(self, trash_bin: TrashBin):
        """Vérifie si l'agent est près de la poubelle"""
        distance = math.sqrt((self.position[0] - trash_bin.rect.centerx)**2 + 
                           (self.position[1] - trash_bin.rect.centery)**2)
        return distance < 35
    
    def is_at_station_entrance(self):
        """Vérifie si l'agent est à l'entrée de la station"""
        station_entrance_x = self.env.station.rect.centerx
        station_entrance_y = self.env.station.rect.y + self.env.station.rect.height
        distance = math.sqrt((self.position[0] - station_entrance_x)**2 + 
                           (self.position[1] - station_entrance_y)**2)
        return distance < 20
    
    def get_status(self):
        """Retourne le statut actuel de l'agent"""
        if self.state == AgentState.MOVING:
            return "🚗 En déplacement"
        elif self.state == AgentState.CLEANING:
            return f"🧹 Nettoyage ({self.cleaning_progress}/60)"
        elif self.state == AgentState.EXITING:
            return "🚪 Traverse porte"
        elif self.state == AgentState.EMPTYING:
            return f"🗑️ Vidange ({self.emptying_progress}/80)"
        elif self.state == AgentState.RESTING:
            return f"🔋 Repos ({self.resting_progress}/120)"
        elif self.state == AgentState.PATROLLING:
            return f"👮 Patrouille {self.patrol_room}"
        elif self.state == AgentState.ENTERING_STATION:
            return f"🏠 Entre en station ({self.entering_progress}/40)"
        else:
            return f"⏳ En attente ({self.collected_dirt}/{self.max_capacity})"
    
    def update(self):
        """Met à jour l'état de l'agent"""
        # Gérer l'ouverture des portes des chambres
        for door in self.env.doors.values():
            door.is_open = self.is_near_door(door)
        
        # Gérer l'ouverture de la porte de la station
        self.env.station.door_open = (self.is_at_station_entrance() or 
                                    self.state == AgentState.ENTERING_STATION or
                                    self.state == AgentState.RESTING)
        
        # Mettre à jour l'état de la station
        self.env.station.charging = (self.state == AgentState.RESTING and 
                                  self.is_in_station_interior)
        
        if self.state == AgentState.IDLE:
            self.handle_idle_state()
        elif self.state == AgentState.MOVING:
            self.handle_moving_state()
        elif self.state == AgentState.CLEANING:
            self.handle_cleaning_state()
        elif self.state == AgentState.EXITING:
            self.handle_exiting_state()
        elif self.state == AgentState.EMPTYING:
            self.handle_emptying_state()
        elif self.state == AgentState.RESTING:
            self.handle_resting_state()
        elif self.state == AgentState.PATROLLING:
            self.handle_patrolling_state()
        elif self.state == AgentState.ENTERING_STATION:
            self.handle_entering_station_state()
    
    def handle_idle_state(self):
        """Gère l'état inactif de l'agent"""
        if self.collected_dirt >= self.max_capacity:
            self.go_empty_trash()
            return
        
        current_room_particles = [p for p in self.env.rooms[self.current_room]["dirt_particles"] if not p.cleaned]
        
        if current_room_particles:
            self.current_particle_target = self.find_nearest_particle(self.current_room)
            if self.current_particle_target:
                self.target_position = [self.current_particle_target.x, self.current_particle_target.y]
                self.state = AgentState.MOVING
                self.env.performance_stats["movements"] += 1
        else:
            if self.env.is_everything_clean() and self.current_room != "station":
                self.return_to_station()
            else:
                dirtiest_room = self.find_dirtiest_room()
                if dirtiest_room and dirtiest_room != self.current_room:
                    self.prepare_exit(dirtiest_room)
    
    def handle_patrolling_state(self):
        """Gère l'état de patrouille"""
        patrol_particles = [p for p in self.env.rooms[self.patrol_room]["dirt_particles"] if not p.cleaned]
        
        if patrol_particles:
            self.current_particle_target = self.find_nearest_particle(self.patrol_room)
            if self.current_particle_target:
                self.target_position = [self.current_particle_target.x, self.current_particle_target.y]
                self.state = AgentState.MOVING
                self.env.performance_stats["movements"] += 1
        else:
            if self.patrol_room == "A":
                self.patrol_room = "B"
                if self.current_room != "B":
                    self.prepare_exit("B")
            else:
                self.env.performance_stats["patrols_completed"] += 1
                self.env.station.last_patrol_time = time.time()
                self.return_to_station()
    
    def start_patrol(self):
        """Démarre une patrouille"""
        self.patrol_room = "A"
        self.state = AgentState.PATROLLING
        if self.current_room != "A":
            self.prepare_exit("A")
    
    def return_to_station(self):
        """Retourne à la station"""
        if self.current_room != "station":
            if self.current_room == "A":
                self.target_position = [320, 175]
            else:
                self.target_position = [470, 175]
            self.state = AgentState.MOVING
            self.target_room = "station"
        else:
            self.enter_station()
    
    def enter_station(self):
        """Entre dans la station"""
        self.target_position = [400, 330]
        self.state = AgentState.MOVING
    
    def go_empty_trash(self):
        """Va vider les déchets dans la poubelle"""
        trash_bin = self.env.trash_bins[self.current_room]
        self.target_position = [trash_bin.rect.centerx, trash_bin.rect.centery]
        self.state = AgentState.MOVING
    
    def prepare_exit(self, target_room: str):
        """Prépare la sortie vers une autre pièce"""
        self.target_room = target_room
        if self.current_room == "A":
            self.target_position = [320, 175]
        elif self.current_room == "B":
            self.target_position = [470, 175]
        elif self.current_room == "station":
            self.target_position = [400, 330]
        self.state = AgentState.MOVING
    
    def handle_moving_state(self):
        """Gère l'état de déplacement de l'agent"""
        dx = self.target_position[0] - self.position[0]
        dy = self.target_position[1] - self.position[1]
        distance = math.sqrt(dx**2 + dy**2)
        
        if distance < 2:
            self.position = self.target_position[:]
            
            if self.target_room is not None:
                if self.target_room == "station" and self.current_room != "station":
                    self.current_room = "station"
                    self.env.agent_position = "station"
                    self.is_in_station_interior = False
                    self.enter_station()
                    self.target_room = None
                else:
                    self.state = AgentState.EXITING
                    self.exit_progress = 0
            elif (self.current_room == "station" and 
                  not self.is_in_station_interior and 
                  self.is_at_station_entrance()):
                self.state = AgentState.ENTERING_STATION
                self.entering_progress = 0
            elif self.current_particle_target:
                self.state = AgentState.CLEANING
                self.cleaning_progress = 0
            elif self.collected_dirt >= self.max_capacity and self.is_near_trash_bin(self.env.trash_bins[self.current_room]):
                self.state = AgentState.EMPTYING
                self.emptying_progress = 0
            else:
                self.state = AgentState.IDLE
        else:
            self.position[0] += (dx / distance) * self.speed
            self.position[1] += (dy / distance) * self.speed
    
    def handle_entering_station_state(self):
        """Gère l'entrée dans la station"""
        self.entering_progress += 1
        
        if self.entering_progress >= 40:
            self.is_in_station_interior = True
            self.position = [400, 300]
            self.state = AgentState.RESTING
            self.resting_progress = 0
    
    def handle_cleaning_state(self):
        """Gère l'état de nettoyage de l'agent"""
        self.cleaning_progress += 1
        
        if self.cleaning_progress >= 60:
            if self.current_particle_target:
                self.current_particle_target.cleaned = True
                self.env.performance_stats["total_cleaned"] += 1
                self.collected_dirt += 1
                
                room = self.env.rooms[self.current_room]
                cleaned_count = len([p for p in room["dirt_particles"] if p.cleaned])
                total_count = len(room["dirt_particles"])
                if total_count > 0:
                    room["cleanliness"] = (cleaned_count / total_count) * 100
                
                if cleaned_count == total_count:
                    room["state"] = RoomState.CLEAN
            
            self.state = AgentState.IDLE
            self.current_particle_target = None
    
    def handle_emptying_state(self):
        """Gère la vidange des déchets dans la poubelle"""
        self.emptying_progress += 1
        
        if self.emptying_progress >= 80:
            trash_bin = self.env.trash_bins[self.current_room]
            trash_bin.fill_level = min(trash_bin.capacity, trash_bin.fill_level + self.collected_dirt)
            self.env.performance_stats["trash_emptied"] += self.collected_dirt
            self.collected_dirt = 0
            
            self.state = AgentState.IDLE
    
    def handle_resting_state(self):
        """Gère l'état de repos dans la station"""
        self.resting_progress += 1
        
        if self.resting_progress >= 120:
            if self.env.should_patrol():
                self.is_in_station_interior = False
                self.position = [400, 330]
                self.start_patrol()
            else:
                self.resting_progress = 0
    
    def handle_exiting_state(self):
        """Gère la sortie de la pièce"""
        self.exit_progress += 1
        
        if self.exit_progress >= 30:
            if self.current_room == "A":
                self.current_room = "B"
                self.position = [480, 175]
            elif self.current_room == "B":
                self.current_room = "A"
                self.position = [310, 175]
            elif self.current_room == "station":
                self.current_room = "A"
                self.position = [350, 250]
                self.is_in_station_interior = False
            
            self.env.agent_position = self.current_room
            self.state = AgentState.IDLE
            self.target_room = None

# ==================== PREMIUM UI COMPONENTS ====================
class UIManager:
    def __init__(self, width: int, height: int):
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("🤖 Aspirateur Intelligent - Système Professionnel")
        self.clock = pygame.time.Clock()
        
        # Système de polices
        self.fonts = {
            "title": pygame.font.SysFont('Arial', 24, bold=True),
            "header": pygame.font.SysFont('Arial', 18, bold=True),
            "normal": pygame.font.SysFont('Arial', 14),
            "small": pygame.font.SysFont('Arial', 11),
            "button": pygame.font.SysFont('Arial', 12, bold=True)
        }
        
        # Création des boutons (SEULEMENT Reset, Pause et Rapide)
        self.buttons = self.create_buttons()
    
    def create_buttons(self) -> List[Button]:
        """Crée les boutons de l'interface"""
        buttons = []
        button_width, button_height = 130, 32
        spacing = 8
        
        start_x = 420
        start_y = 370
        
        # Boutons simplifiés - seulement Reset, Pause et Rapide
        button_definitions = [
            ("🔄 Reset", "reset"),
            ("⏸️ Pause", "pause"),
            ("⚡ Rapide", "fast"),
        ]
        
        for i, (text, action) in enumerate(button_definitions):
            rect = pygame.Rect(start_x, start_y + i * (button_height + spacing), button_width, button_height)
            buttons.append(Button(rect, text, action))
        
        return buttons
    
    def draw_rounded_rect(self, surface, rect, color, corner_radius=10):
        """Dessine un rectangle aux coins arrondis"""
        x, y, width, height = rect
        
        pygame.draw.rect(surface, color, (x + corner_radius, y, width - 2*corner_radius, height))
        pygame.draw.rect(surface, color, (x, y + corner_radius, width, height - 2*corner_radius))
        
        pygame.draw.circle(surface, color, (x + corner_radius, y + corner_radius), corner_radius)
        pygame.draw.circle(surface, color, (x + width - corner_radius, y + corner_radius), corner_radius)
        pygame.draw.circle(surface, color, (x + corner_radius, y + height - corner_radius), corner_radius)
        pygame.draw.circle(surface, color, (x + width - corner_radius, y + height - corner_radius), corner_radius)
    
    def draw_button(self, button: Button):
        """Dessine un bouton avec des effets de survol"""
        color = Colors.BUTTON_ACTIVE if button.active else Colors.BUTTON_HOVER if button.hovered else Colors.BUTTON_NORMAL
        
        shadow_rect = pygame.Rect(button.rect.x + 2, button.rect.y + 2, button.rect.width, button.rect.height)
        self.draw_rounded_rect(self.screen, shadow_rect, Colors.SHADOW, 6)
        
        self.draw_rounded_rect(self.screen, button.rect, color, 6)
        pygame.draw.rect(self.screen, Colors.DARK, button.rect, 1, border_radius=6)
        
        text_surface = self.fonts["button"].render(button.text, True, Colors.LIGHT)
        text_rect = text_surface.get_rect(center=button.rect.center)
        self.screen.blit(text_surface, text_rect)
    
    def draw_station(self, station: Station, agent_pos: Tuple[int, int], is_agent_here: bool, is_agent_inside: bool):
        """Dessine la station de repos"""
        x, y = station.rect.x, station.rect.y
        width, height = station.rect.width, station.rect.height
        
        # Ombre de la station
        shadow_rect = (x + 3, y + 3, width, height)
        self.draw_rounded_rect(self.screen, shadow_rect, Colors.SHADOW, 8)
        
        # Corps principal de la station
        station_color = Colors.CHARGING if station.charging else Colors.STATION
        self.draw_rounded_rect(self.screen, station.rect, station_color, 8)
        
        # Intérieur de la station
        if is_agent_inside:
            pygame.draw.rect(self.screen, Colors.STATION_INTERIOR, station.interior_rect, border_radius=5)
            pygame.draw.rect(self.screen, Colors.DARK, station.interior_rect, 1, border_radius=5)
        
        # Bordure élégante
        pygame.draw.rect(self.screen, Colors.DARK, (x, y, width, height), 2, border_radius=8)
        
        # Porte de la station
        door_color = (80, 100, 130) if not station.door_open else (100, 120, 150)
        door_rect = pygame.Rect(x + width//2 - 8, y + height - 15, 16, 15)
        pygame.draw.rect(self.screen, door_color, door_rect, border_radius=2)
        
        # Panneau de contrôle
        control_panel_rect = (x + 10, y + 8, width - 20, 18)
        pygame.draw.rect(self.screen, (30, 30, 40), control_panel_rect, border_radius=3)
        
        # Texte du panneau
        status_text = "CHARGING" if station.charging else "STANDBY"
        status_color = Colors.CHARGING if station.charging else Colors.LIGHT
        status_surface = self.fonts["small"].render(status_text, True, status_color)
        self.screen.blit(status_surface, (x + width//2 - status_surface.get_width()//2, y + 12))
        
        # Lumières LED
        for i in range(2):
            led_color = Colors.SUCCESS if station.charging else Colors.WARNING
            pygame.draw.circle(self.screen, led_color, (x + 12 + i*8, y + height - 8), 2)
        
        # Indicateur de prochaine patrouille
        next_patrol = max(0, 20 - int(time.time() - station.last_patrol_time))
        patrol_text = f"P:{next_patrol}s"
        patrol_surface = self.fonts["small"].render(patrol_text, True, Colors.LIGHT)
        self.screen.blit(patrol_surface, (x + width//2 - patrol_surface.get_width()//2, y + 30))
        
        # Dessiner l'agent
        if is_agent_here and is_agent_inside:
            interior_x = station.interior_rect.centerx
            interior_y = station.interior_rect.centery
            self.draw_agent(interior_x, interior_y, False)
        elif is_agent_here and not is_agent_inside:
            self.draw_agent(agent_pos[0], agent_pos[1], False)
    
    def draw_trash_bin(self, trash_bin: TrashBin):
        """Dessine une poubelle avec indicateur de remplissage"""
        x, y = trash_bin.rect.x, trash_bin.rect.y
        width, height = trash_bin.rect.width, trash_bin.rect.height
        
        pygame.draw.rect(self.screen, Colors.TRASH, (x, y, width, height))
        pygame.draw.rect(self.screen, Colors.DARK, (x, y, width, height), 2)
        
        pygame.draw.rect(self.screen, (60, 60, 60), (x - 2, y - 5, width + 4, 5))
        
        if trash_bin.fill_level > 0:
            fill_height = (trash_bin.fill_level / trash_bin.capacity) * (height - 10)
            fill_y = y + height - 5 - fill_height
            pygame.draw.rect(self.screen, Colors.DANGER, (x + 5, fill_y, width - 10, fill_height))
    
    def draw_plant(self, x: int, y: int):
        """Dessine une plante décorative"""
        pygame.draw.rect(self.screen, (150, 75, 0), (x, y, 20, 15))
        pygame.draw.circle(self.screen, Colors.PLANT, (x + 10, y - 5), 8)
        pygame.draw.circle(self.screen, Colors.PLANT, (x + 3, y - 2), 6)
        pygame.draw.circle(self.screen, Colors.PLANT, (x + 17, y - 2), 6)
    
    def draw_poster(self, x: int, y: int, room_id: str):
        """Dessine un poster sur le mur"""
        pygame.draw.rect(self.screen, Colors.WOOD, (x, y, 40, 30))
        pygame.draw.rect(self.screen, Colors.DARK, (x, y, 40, 30), 2)
        
        if room_id == "A":
            pygame.draw.rect(self.screen, (100, 150, 255), (x + 5, y + 5, 30, 20))
        else:
            pygame.draw.rect(self.screen, (100, 255, 150), (x + 5, y + 5, 30, 20))
    
    def draw_room(self, room_id: str, room_data: dict, x: int, y: int, is_agent_here: bool, 
                  agent_pos: Tuple[int, int], door: Door, trash_bin: TrashBin):
        """Dessine une chambre avec meubles détaillés"""
        room_width, room_height = 300, 250
        
        pygame.draw.rect(self.screen, Colors.WALL, (x, y, room_width, room_height))
        
        for i in range(0, room_width, 20):
            pygame.draw.line(self.screen, (230, 230, 230), (x + i, y), (x + i, y + room_height), 1)
        for i in range(0, room_height, 20):
            pygame.draw.line(self.screen, (230, 230, 230), (x, y + i), (x + room_width, y + i), 1)
        
        pygame.draw.rect(self.screen, Colors.DARK, (x, y, room_width, room_height), 2)
        
        carpet_color = Colors.CARPET_A if room_id == "A" else Colors.CARPET_B
        pygame.draw.rect(self.screen, carpet_color, (x + 50, y + 80, 200, 120))
        pygame.draw.rect(self.screen, (carpet_color[0]-20, carpet_color[1]-20, carpet_color[2]-20), 
                        (x + 70, y + 100, 160, 80), 2)
        pygame.draw.rect(self.screen, Colors.DARK, (x + 50, y + 80, 200, 120), 1)
        
        # Lit
        bed_x, bed_y = x + 60, y + 150
        pygame.draw.rect(self.screen, (180, 140, 140), (bed_x, bed_y, 80, 60))
        pygame.draw.rect(self.screen, (200, 180, 180), (bed_x + 5, bed_y + 5, 70, 30))
        pygame.draw.rect(self.screen, (255, 255, 255), (bed_x + 10, bed_y + 10, 60, 15))
        pygame.draw.rect(self.screen, (160, 120, 120), (bed_x + 5, bed_y + 35, 70, 20))
        pygame.draw.line(self.screen, (140, 100, 100), (bed_x + 5, bed_y + 45), (bed_x + 75, bed_y + 45), 2)
        
        # Table de nuit
        nightstand_x, nightstand_y = x + 150, y + 160
        pygame.draw.rect(self.screen, Colors.WOOD, (nightstand_x, nightstand_y, 30, 40))
        pygame.draw.rect(self.screen, Colors.DARK, (nightstand_x, nightstand_y, 30, 40), 1)
        pygame.draw.rect(self.screen, (Colors.WOOD[0]-20, Colors.WOOD[1]-20, Colors.WOOD[2]-20), 
                        (nightstand_x + 5, nightstand_y + 15, 20, 5))
        
        # Lampe
        pygame.draw.rect(self.screen, (180, 180, 100), (nightstand_x + 12, nightstand_y - 15, 6, 15))
        pygame.draw.circle(self.screen, (200, 200, 100), (nightstand_x + 15, nightstand_y - 20), 8)
        
        # Chaise
        chair_x, chair_y = x + 200, y + 160
        pygame.draw.rect(self.screen, (120, 80, 40), (chair_x, chair_y, 25, 30))
        pygame.draw.rect(self.screen, (150, 100, 50), (chair_x, chair_y + 30, 25, 5))
        pygame.draw.rect(self.screen, (100, 60, 20), (chair_x, chair_y + 35, 3, 10))
        pygame.draw.rect(self.screen, (100, 60, 20), (chair_x + 22, chair_y + 35, 3, 10))
        
        # Fenêtre
        window_x, window_y = x + 230, y + 30
        pygame.draw.rect(self.screen, (200, 220, 255), (window_x, window_y, 50, 40))
        pygame.draw.rect(self.screen, (100, 80, 60), (window_x - 3, window_y - 3, 56, 46))
        pygame.draw.line(self.screen, Colors.DARK, (window_x + 25, window_y), (window_x + 25, window_y + 40), 2)
        pygame.draw.line(self.screen, Colors.DARK, (window_x, window_y + 20), (window_x + 50, window_y + 20), 2)
        
        # Porte
        door_color = (100, 70, 40) if not door.is_open else (120, 90, 60)
        if room_id == "A":
            door_rect = pygame.Rect(x + room_width - 10, y + 80, 10, 60)
        else:
            door_rect = pygame.Rect(x, y + 80, 10, 60)
        
        pygame.draw.rect(self.screen, door_color, door_rect)
        pygame.draw.rect(self.screen, Colors.DARK, door_rect, 1)
        pygame.draw.rect(self.screen, (door_color[0]-15, door_color[1]-15, door_color[2]-15), 
                        (door_rect.x + 2, door_rect.y + 10, 6, 15))
        pygame.draw.rect(self.screen, (door_color[0]-15, door_color[1]-15, door_color[2]-15), 
                        (door_rect.x + 2, door_rect.y + 35, 6, 15))
        
        handle_pos = (door_rect.centerx - 3, door_rect.centery) if room_id == "A" else (door_rect.centerx + 3, door_rect.centery)
        pygame.draw.circle(self.screen, (200, 200, 200), handle_pos, 3)
        
        # Plante
        if room_id == "A":
            self.draw_plant(x + 80, y + 50)
        else:
            self.draw_plant(x + 200, y + 50)
        
        # Poster
        if room_id == "A":
            self.draw_poster(x + 100, y + 40, room_id)
        else:
            self.draw_poster(x + 160, y + 40, room_id)
        
        # Poubelle
        self.draw_trash_bin(trash_bin)
        
        # Indicateur de propreté
        cleanliness = room_data["cleanliness"]
        indicator_color = Colors.SUCCESS if cleanliness > 70 else Colors.WARNING if cleanliness > 30 else Colors.DANGER
        pygame.draw.circle(self.screen, indicator_color, (x + 15, y + 15), 6)
        
        # Particules de saleté
        for particle in room_data["dirt_particles"]:
            if not particle.cleaned:
                self.draw_dirt_particle(particle)
        
        # Agent
        if is_agent_here:
            self.draw_agent(agent_pos[0], agent_pos[1], room_data["state"] == RoomState.CLEANING)
    
    def draw_dirt_particle(self, particle: DirtParticle):
        """Dessine une particule de saleté réaliste"""
        colors = {
            "dust": (150, 150, 150),
            "food": (210, 180, 140),
            "mud": (101, 67, 33)
        }
        
        color = colors.get(particle.type, Colors.DANGER)
        pygame.draw.circle(self.screen, color, (particle.x, particle.y), particle.size)
    
    def draw_agent(self, x: int, y: int, is_cleaning: bool):
        """Dessine l'agent aspirateur"""
        pygame.draw.circle(self.screen, Colors.PRIMARY, (x, y), 12)
        pygame.draw.circle(self.screen, Colors.SECONDARY, (x, y), 12, 2)
        
        vacuum_length = 15
        pygame.draw.line(self.screen, Colors.DARK, (x, y), (x + vacuum_length, y), 2)
        
        head_color = Colors.ACCENT if is_cleaning else Colors.SUCCESS
        pygame.draw.circle(self.screen, head_color, (x, y - 10), 8)
        
        pygame.draw.circle(self.screen, Colors.LIGHT, (x - 2, y - 10), 1)
        pygame.draw.circle(self.screen, Colors.LIGHT, (x + 2, y - 10), 1)
        
        if is_cleaning:
            for i in range(2):
                particle_x = x + vacuum_length + random.randint(-2, 2)
                particle_y = y + random.randint(-4, 4)
                pygame.draw.circle(self.screen, Colors.LIGHT, (particle_x, particle_y), 1)
    
    def draw_dashboard(self, agent):
        """Dessine le tableau de bord SANS historique des actions"""
        dashboard_rect = (0, 320, 800, 280)
        self.draw_rounded_rect(self.screen, dashboard_rect, Colors.SURFACE, 0)
        pygame.draw.rect(self.screen, Colors.SHADOW, (0, 320, 800, 5))
        
        title_text = self.fonts["title"].render("🤖 Tableau de Commande Professionnel", True, Colors.DARK)
        self.screen.blit(title_text, (20, 340))
        
        # ===== COLONNE GAUCHE - STATISTIQUES =====
        stats_x = 20
        stats_y = 370
        
        stats_title = self.fonts["header"].render("📊 Statistiques", True, Colors.PRIMARY)
        self.screen.blit(stats_title, (stats_x, stats_y))
        
        next_patrol = max(0, 20 - int(time.time() - agent.env.station.last_patrol_time))
        
        stats_data = [
            f"🧹 Particules nettoyées: {agent.env.performance_stats['total_cleaned']}",
            f"🗑️ Déchets vidés: {agent.env.performance_stats['trash_emptied']}",
            f"👮 Patrouilles: {agent.env.performance_stats['patrols_completed']}",
            f"🚗 Déplacements: {agent.env.performance_stats['movements']}",
            f"⏱️ Temps actif: {int(agent.env.performance_stats['time_working'])}s",
            f"🎯 Statut: {agent.get_status()}",
            f"🏠 Position: {agent.current_room.title()}",
            f"📊 Propreté A: {agent.env.rooms['A']['cleanliness']:.0f}%",
            f"📊 Propreté B: {agent.env.rooms['B']['cleanliness']:.0f}%",
            f"⏰ Prochaine patrouille: {next_patrol}s"
        ]
        
        for i, stat in enumerate(stats_data):
            stat_text = self.fonts["normal"].render(stat, True, Colors.DARK)
            self.screen.blit(stat_text, (stats_x, stats_y + 25 + i * 20))
        
        # ===== COLONNE DROITE - BOUTONS =====
        buttons_title = self.fonts["header"].render("🎮 Contrôles", True, Colors.PRIMARY)
        self.screen.blit(buttons_title, (420, 340))
        
        # Dessiner les boutons
        for button in self.buttons:
            self.draw_button(button)
    
    def check_button_hover(self, mouse_pos):
        """Vérifie le survol des boutons"""
        for button in self.buttons:
            button.hovered = button.rect.collidepoint(mouse_pos)
    
    def get_button_click(self, mouse_pos):
        """Retourne l'action du bouton cliqué"""
        for button in self.buttons:
            if button.rect.collidepoint(mouse_pos):
                return button.action
        return None

# ==================== MAIN SIMULATION ====================
class IntelligentVacuumSimulation:
    def __init__(self):
        self.ui = UIManager(800, 600)
        self.env = SmartEnvironment()
        self.agent = IntelligentVacuumAgent(self.env)
        self.running = True
        self.paused = False
        self.fast_mode = False
        self.last_update_time = time.time()
    
    def handle_events(self):
        """Gère les événements utilisateur"""
        mouse_pos = pygame.mouse.get_pos()
        self.ui.check_button_hover(mouse_pos)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                button_action = self.ui.get_button_click(mouse_pos)
                if button_action:
                    self.handle_button_action(button_action)
    
    def handle_button_action(self, action: str):
        """Gère les actions des boutons - SIMPLIFIÉ"""
        if action == "reset":
            self.reset_simulation()
        elif action == "pause":
            self.paused = not self.paused
            self.update_button_states()
        elif action == "fast":
            self.fast_mode = not self.fast_mode
            self.update_button_states()
    
    def update_button_states(self):
        """Met à jour l'état des boutons"""
        for button in self.ui.buttons:
            if "Pause" in button.text:
                button.text = "▶️ Reprendre" if self.paused else "⏸️ Pause"
                button.active = self.paused
            elif "Rapide" in button.text:
                button.active = self.fast_mode
                button.text = "🐢 Normal" if self.fast_mode else "⚡ Rapide"
    
    def reset_simulation(self):
        """Réinitialise complètement la simulation"""
        self.env = SmartEnvironment()
        self.agent = IntelligentVacuumAgent(self.env)
        self.paused = False
        self.fast_mode = False
        self.update_button_states()
    
    def update_simulation(self):
        """Met à jour la logique de simulation"""
        if self.paused:
            return
        
        current_time = time.time()
        delta_time = current_time - self.last_update_time
        
        self.env.performance_stats["time_working"] += delta_time
        
        # Ajouter de la saleté automatiquement
        self.env.add_dirt_particles()
        
        update_interval = 0.01 if self.fast_mode else 0.03
        if current_time - self.last_update_time > update_interval:
            self.agent.update()
            self.last_update_time = current_time
    
    def run(self):
        """Boucle principale de la simulation"""
        try:
            while self.running:
                self.handle_events()
                self.update_simulation()
                
                # RENDERING
                self.ui.screen.fill(Colors.BACKGROUND)
                
                # Dessiner les chambres
                self.ui.draw_room("A", self.env.rooms["A"], 50, 50, 
                                self.agent.current_room == "A", self.agent.position, 
                                self.env.doors["A"], self.env.trash_bins["A"])
                self.ui.draw_room("B", self.env.rooms["B"], 450, 50, 
                                self.agent.current_room == "B", self.agent.position, 
                                self.env.doors["B"], self.env.trash_bins["B"])
                
                # Dessiner la station
                self.ui.draw_station(self.env.station, self.agent.position, 
                                   self.agent.current_room == "station",
                                   self.agent.is_in_station_interior)
                
                # Dessiner le tableau de bord SANS historique
                self.ui.draw_dashboard(self.agent)
                
                # Indicateurs d'état
                if self.paused:
                    self.draw_overlay("⏸️ PAUSE", Colors.WARNING)
                elif self.fast_mode:
                    self.draw_overlay("⚡ MODE RAPIDE", Colors.ACCENT)
                
                pygame.display.flip()
                self.ui.clock.tick(60)
            
            pygame.quit()
        except Exception as e:
            print(f"Erreur dans la boucle principale: {e}")
            pygame.quit()
    
    def draw_overlay(self, text: str, color: Tuple[int, int, int]):
        """Dessine un overlay d'état"""
        overlay = pygame.Surface((800, 600), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        self.ui.screen.blit(overlay, (0, 0))
        
        text_surface = self.ui.fonts["title"].render(text, True, color)
        text_rect = text_surface.get_rect(center=(400, 300))
        self.ui.screen.blit(text_surface, text_rect)

# Lancement de la simulation
if __name__ == "__main__":
    try:
        simulation = IntelligentVacuumSimulation()
        simulation.run()
    except Exception as e:
        print(f"Erreur au lancement: {e}")
