import sys
from time import sleep
import pygame
from random import *

from settings import Settings
from game_stats import GameStats
from scoreboard import Scoreboard
from button import Button
from ship import Ship
from bullet import Bullet
from alien import Alien
 

class AlienInvasion:
    """Class to manage overall game behavior"""
    def __init__(self):
        """Initilize the game and create game resources"""
        pygame.init()


        self.clock= pygame.time.Clock()
        self.settings=Settings()

        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.settings.screen_width = self.screen.get_rect().width
        self.settings.screen_height = self.screen.get_rect().height

        self.image=pygame.image.load('Assets/images/bg2.png')
        self.image=pygame.transform.scale(self.image, (2000, 1200))
        self.rect=self.image.get_rect()

        pygame.display.set_caption("Planet Defender")
        #i'll probably create an icon here later

        #create an instance to store game statistics, and create a scoreboard.
        self.stats = GameStats(self)
        self.sb = Scoreboard(self)

        self.bg_clr=(230,230,230)

        self.ship=Ship(self)
        self.bullets = pygame.sprite.Group()
        self.aliens = pygame.sprite.Group()

        self.at_edge=False

        self._create_fleet()

        #start Alien Invasion in an inactive state.
        self.game_active = False

        #make the Play button.
        self.play_button = Button(self, "Play")

    def run_game(self):
        """Houses main gameloop"""

        while True:
            self._check_events()
            if self.game_active:
                self.ship.update()
                self._update_bullets()
                self._update_aliens()
            
            #redraw the screen
            self._update_screen()
            
            #make the most recently drawn screen visible
            pygame.display.flip()
            self.clock.tick(60)

    def _check_events(self):
        """Watch for keyboard and mouse inputs"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                self._check_play_button(mouse_pos)
            elif event.type == pygame.KEYDOWN:
                self._check_keydown_events(event)
            elif event.type == pygame.KEYUP:
                self._check_keyup_events(event)

    def _check_play_button(self, mouse_pos):
        """Start a new game when the player clicks Play."""
        button_clicked = self.play_button.rect.collidepoint(mouse_pos)
        if button_clicked and not self.game_active:
            # Reset the game settings.
            self.settings.initialize_dynamic_settings()
            
            #reset the game statistics.
            self.stats.reset_stats()
            self.sb.prep_score()
            self.sb.prep_level()
            self.sb.prep_ships()
            self.game_active = True

            #get rid of any remaining bullets and aliens.
            self.bullets.empty()
            self.aliens.empty()

            #create a new fleet and center the ship.
            self._create_fleet()
            self.ship.center_ship()

            #hide the mouse cursor.
            pygame.mouse.set_visible(False)

    def _check_keydown_events(self, event):
        """Respond to keypresses."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = True
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = True
        elif event.key == pygame.K_q:
            sys.exit()
        elif event.key == pygame.K_SPACE:
            self._fire_bullet()

    def _check_keyup_events(self, event):
        """Respond to key releases."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = False
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = False


    def _create_fleet(self):
        """Create the fleet of aliens."""
        #create an alien and keep adding aliens until there's no room left.
        #spacing between aliens is one alien width and one alien height.
        alien = Alien(self,2)
        alien_width, alien_height = alien.rect.size

        current_x, current_y = alien_width, alien_height+150
        while current_y < (self.settings.screen_height - 4 -150):
            while current_x < (self.settings.screen_width - 2 * alien_width):
                self._create_alien(current_x, current_y)
                current_x += 2 * alien_width

            #finished a row; reset x value, and increment y value.
            current_x = alien_width
            current_y += 2 * alien_height

    def _create_alien(self, x_position, y_position):
        """Create an alien and place it in the fleet."""
        num=randint(0,7)
        if not num:
            num=randint(0,5)
            if num:
                new_alien = Alien(self,"bonus")
            else:
                new_alien = Alien(self,"boss")
        else:
            new_alien = Alien(self,"reg")
        new_alien.x = x_position
        new_alien.rect.x = x_position
        new_alien.rect.y = y_position
        new_alien.y=y_position
        self.aliens.add(new_alien)

    def _fire_bullet(self):
        """Create a new bullet and add it to the bullets group."""
        if len(self.bullets) < self.settings.bullets_allowed:
            new_bullet = Bullet(self)
            self.bullets.add(new_bullet)

    def _update_bullets(self):
        """Update position of bullets and get rid of old bullets."""
        #update bullet positions.
        self.bullets.update()

        #get rid of bullets that have disappeared.
        for bullet in self.bullets.copy():
            if bullet.rect.bottom <= 0:
                 self.bullets.remove(bullet)

        self._check_bullet_alien_collisions()

    def _check_bullet_alien_collisions(self): #one of the most important functions by far
        """Respond to bullet-alien collisions."""
        #remove any bullets and aliens that have collided.
        collisions = pygame.sprite.groupcollide(
                self.bullets, self.aliens, True, False)

        if collisions:
            for aliens in collisions.values():
                for i in aliens:
                    if i.type=="bonus": #bonus
                        self.stats.score += self.settings.alien_points * 5
                        aliens.remove(i)
                        i.trigger_fade=True
                    if i.type=="boss": #boss
                        i.hits+=1
                        if i.hits==2:
                            self.stats.score += self.settings.alien_points * 3
                            i.trigger_fade=True
                        aliens.remove(i)
                    else: #reg
                        i.trigger_fade=True
                self.stats.score += self.settings.alien_points * len(aliens) #leftover (just regulars for now)
            self.stats.score += self.settings.alien_points
            self.sb.prep_score()
            self.sb.check_high_score()

        if not self.aliens:
            #destroy existing bullets and create new fleet.
            self.bullets.empty()
            self._create_fleet()
            self.settings.increase_speed()
            #increase level.
            self.stats.level += 1
            self.sb.prep_level()

    def _update_aliens(self):
        """Check if the fleet is at an edge, then update positions."""
        self._check_fleet_edges()
        self.aliens.update()

        #look for alien-ship collisions.
        if pygame.sprite.spritecollideany(self.ship, self.aliens):
            self._ship_hit()

        #look for aliens hitting the bottom of the screen.
        self._check_aliens_bottom()           

    def _check_fleet_edges(self):
        """Respond appropriately if any aliens have reached an edge."""
        for alien in self.aliens.sprites():
            if alien.check_edges():
                if alien.rect.right>=self.settings.screen_width:
                    self._change_fleet_direction(True)
                elif alien.rect.left<=self.settings.screen_width:
                    self._change_fleet_direction(False)
                break

    def _check_aliens_bottom(self):
        """Check if any aliens have reached the bottom of the screen."""
        for alien in self.aliens.sprites():
            if alien.rect.bottom >= self.settings.screen_height:
                # Treat this the same as if the ship got hit.
                self._ship_hit()
                break

    def _change_fleet_direction(self,left):
        """Drop the entire fleet and change the fleet's direction."""
        for alien in self.aliens.sprites():
            alien.y += self.settings.fleet_drop_speed
            #alien.rect.y += self.settings.fleet_drop_speed
        if left:
            self.settings.fleet_direction = -1
        else:
            self.settings.fleet_direction = 1

    def _ship_hit(self):
        """Respond to the ship being hit by an alien."""
        if self.stats.ships_left > 0:

            #decrement ships_left and update scoreboard.
            self.stats.ships_left -= 1
            self.sb.prep_ships()

            #get rid of any remaining bullets and aliens.
            self.bullets.empty()
            self.aliens.empty()

            #create a new fleet and center the ship.
            self._create_fleet()
            self.ship.center_ship()

            sleep(0.5) #pause.
        else:
            #I'll probably put this in its own func for the final project
            #For readability as a end of wave sort of thing. Abstraction.
            self.game_active = False
            pygame.mouse.set_visible(True)

    def _update_screen(self):
        """Update images on the screen, and flip to the new screen."""
        #self.screen.fill(self.settings.bg_clr)
        self.screen.blit(self.image, self.rect)
        for bullet in self.bullets.sprites():
            bullet.draw_bullet()
        self.ship.blitme()
        self.aliens.draw(self.screen)

        #draw the score information.
        self.sb.show_score()

        #draw the play button if the game is inactive.
        if not self.game_active:
            self.play_button.draw_button()
        

if __name__ == '__main__':
    #make a game instance and run
    ai=AlienInvasion()
    ai.run_game()