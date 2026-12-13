import fluxer
import asyncio
from operator import attrgetter
import config
import database
import utils
import logging

logger = logging.getLogger('evil_bot')

def clean_content(message):
    content = message.content
    for user in message.mentions:
        content = content.replace(f"<@{user.id}>", f"@{user.display_name}")
        content = content.replace(f"<@!{user.id}>", f"@{user.display_name}")
    return content

class Fluxer(fluxer.Client):
    def __init__(self):
        logger.info("Initializing Fluxer")
        super().__init__(
            intents=fluxer.Intents.default() | fluxer.Intents.MESSAGE_CONTENT,
            api_url=config.FLUXER_API_URL
        )
        self.commands = {
            'set': self.set_prompt,
            'get': self.get_prompt,
            'default': self.default,
            'trigger': self.trigger,
            'random': self.random_cmd,
            'help': self.help_cmd
        }
        self.event(self.on_ready)
        self.event(self.on_message)
        logger.info("Fluxer initialization complete")

    async def setup_hook(self):
        logger.info("Running setup_hook: initializing database")
        database.init_db()

    async def on_ready(self):
        logger.info(f"{config.BOT_NAME} has risen on Fluxer! Logged in as {self.user}")

    async def send_embed(self, message, embed):
        await message.channel.send(embed=fluxer.Embed.from_dict(embed.to_dict()))

    async def is_admin(self, guild_id, user_id):
        guild = await self._http.get_guild(guild_id)
        if int(guild['owner_id']) == user_id:
            return True

        member = await self._http.get_guild_member(guild_id, user_id)
        roles = await self._http.get_guild_roles(guild_id)
        member_roles = [int(r) for r in member.get('roles', [])]

        permissions = 0
        for role in roles:
            if int(role['id']) == guild_id or int(role['id']) in member_roles:
                permissions |= int(role['permissions'])
        return bool(permissions & fluxer.Permissions.ADMINISTRATOR)

    async def help_cmd(self, message, guild_id, args):
        logger.debug("Generating bot help overview")
        em = utils.create_embed("Evil Bot Commands", "Here are my evil commands!")
        em.add_field(name="!set", value="Set my evil personality", inline=False)
        em.add_field(name="!get", value="Show my current evil personality", inline=False)
        em.add_field(name="!default", value="Reset all settings to default", inline=False)
        em.add_field(name="!trigger", value="Control what words summon me", inline=False)
        em.add_field(name="!random", value="Control my random evil appearances", inline=False)
        await self.send_embed(message, em)

    async def set_prompt(self, message, guild_id, prompt):
        logger.debug(f"Set command called by {message.author.id}")
        if not prompt:
            logger.debug("No prompt provided, sending help message")
            await self.send_embed(message, utils.create_help_embed(
                "Set Prompt",
                "Set my evil personality!",
                ["!set You are Evil Bot..."]
            ))
            return

        success = False
        if guild_id is None:
            logger.debug(f"Setting DM prompt for user {message.author.id}")
            success = database.set_dm_prompt(message.author.id, prompt)
        else:
            logger.debug(f"Attempting to set server prompt for {guild_id}")
            if not await self.is_admin(guild_id, message.author.id):
                logger.warning(f"Permission denied for user {message.author.id}")
                await self.send_embed(message, utils.no_permission_embed())
                return
            success = database.set_server_prompt(guild_id, prompt)

        if success:
            logger.info("Prompt updated successfully")
            await self.send_embed(message, utils.create_embed(
                "Personality Updated",
                f"I have updated my personality!\n```{prompt[:4000]}```"
            ))
        else:
            logger.error("Failed to update prompt")
            await self.send_embed(message, utils.error_embed(
                "Error",
                "Failed to update the system prompt."
            ))

    async def get_prompt(self, message, guild_id, args):
        logger.debug(f"Get command called by {message.author.id}")
        if guild_id is None:
            logger.debug(f"Getting DM prompt for user {message.author.id}")
            prompt = database.get_dm_prompt(message.author.id)
        else:
            logger.debug(f"Getting server prompt for {guild_id}")
            prompt = database.get_server_prompt(guild_id)

        await self.send_embed(message, utils.create_embed(
            "Current Prompt",
            f"Here's how I'm currently configured to behave\n```{prompt[:4000]}```"
        ))

    async def default(self, message, guild_id, args):
        logger.debug(f"Default command called by {message.author.id}")
        if guild_id is None:
            logger.debug(f"Resetting DM settings for user {message.author.id}")
            if database.set_dm_prompt(message.author.id, config.DEFAULT_PERSONA):
                await self.send_embed(message, utils.create_embed(
                    "Settings Reset",
                    "Your DM settings have been reset to default."
                ))
            else:
                logger.error("Failed to reset DM settings")
                await self.send_embed(message, utils.error_embed(
                    "Error",
                    "Failed to reset settings."
                ))
            return

        logger.debug(f"Attempting to reset server settings for {guild_id}")
        if not await self.is_admin(guild_id, message.author.id):
            logger.warning(f"Permission denied for user {message.author.id}")
            await self.send_embed(message, utils.no_permission_embed())
            return

        if database.reset_server_settings(guild_id):
            logger.info("Server settings reset successfully")
            await self.send_embed(message, utils.create_embed(
                "Settings Reset",
                "All settings have been reset to default values."
            ))
        else:
            logger.error("Failed to reset server settings")
            await self.send_embed(message, utils.error_embed(
                "Error",
                "Failed to reset settings."
            ))

    async def trigger(self, message, guild_id, args):
        logger.debug(f"Trigger command called by {message.author.id} with args: {args}")
        if guild_id is None:
            logger.debug("Trigger command used in DM, sending error")
            await self.send_embed(message, utils.error_embed(
                "DM Not Supported",
                "Trigger words can only be managed in servers."
            ))
            return

        if not args:
            logger.debug("No action provided, sending help")
            await self.send_embed(message, utils.create_help_embed(
                "Trigger Words",
                "Manage words that make me respond",
                ["!trigger list", "!trigger add evil overlord", "!trigger remove evil overlord"]
            ))
            return

        parts = args.split(maxsplit=1)
        action = parts[0].lower()
        word = parts[1] if len(parts) > 1 else None

        if action != 'list' and not await self.is_admin(guild_id, message.author.id):
            logger.warning(f"Permission denied for user {message.author.id}")
            await self.send_embed(message, utils.no_permission_embed())
            return

        settings = database.get_server_settings(guild_id)
        if not settings:
            logger.error(f"Failed to get settings for server {guild_id}")
            await self.send_embed(message, utils.error_embed("Error", "Failed to get server settings."))
            return

        trigger_words = settings['trigger_words']

        if action == 'list':
            logger.debug("Listing trigger words")
            words_text = "\n".join([f"• {word}" for word in trigger_words]) or "No trigger words set."
            await self.send_embed(message, utils.create_embed(
                "Trigger Words",
                "These words trigger a response.",
                [{'name': "Current Triggers", 'value': words_text}]
            ))

        elif action == 'add' and word:
            logger.debug(f"Adding trigger word: {word}")
            if word.lower() in [w.lower() for w in trigger_words]:
                await self.send_embed(message, utils.error_embed(
                    "Duplicate Trigger",
                    "That trigger word already exists."
                ))
                return

            trigger_words.append(word.lower())
            if database.set_trigger_words(guild_id, trigger_words):
                logger.info(f"Added trigger word: {word}")
                await self.send_embed(message, utils.create_embed(
                    "Trigger Added",
                    f"Added new trigger word: `{word}`"
                ))
            else:
                logger.error("Failed to add trigger word")
                await self.send_embed(message, utils.error_embed(
                    "Error",
                    "Failed to add trigger word."
                ))

        elif action == 'remove' and word:
            logger.debug(f"Removing trigger word: {word}")
            word_lower = word.lower()
            if word_lower not in [w.lower() for w in trigger_words]:
                await self.send_embed(message, utils.error_embed(
                    "Unknown Trigger",
                    "That trigger word doesn't exist."
                ))
                return

            trigger_words = [w for w in trigger_words if w.lower() != word_lower]
            if database.set_trigger_words(guild_id, trigger_words):
                logger.info(f"Removed trigger word: {word}")
                await self.send_embed(message, utils.create_embed(
                    "Trigger Removed",
                    f"Removed trigger word: `{word}`"
                ))
            else:
                logger.error("Failed to remove trigger word")
                await self.send_embed(message, utils.error_embed(
                    "Error",
                    "Failed to remove trigger word."
                ))

        else:
            logger.debug("Invalid trigger command action")
            await self.send_embed(message, utils.create_help_embed(
                "Invalid Action",
                "Please use a valid action.",
                ["!trigger list", "!trigger add <word>", "!trigger remove <word>"]
            ))

    async def random_cmd(self, message, guild_id, args):
        logger.debug(f"Random command called by {message.author.id} with args: {args}")
        if guild_id is None:
            logger.debug("Random command used in DM, sending error")
            await self.send_embed(message, utils.error_embed(
                "DM Not Supported",
                "Random responses can only be managed in servers."
            ))
            return

        parts = args.split()
        action = parts[0].lower() if parts else 'status'

        if action != 'status' and not await self.is_admin(guild_id, message.author.id):
            logger.warning(f"Permission denied for user {message.author.id}")
            await self.send_embed(message, utils.no_permission_embed())
            return

        settings = database.get_server_settings(guild_id)
        if not settings:
            logger.error(f"Failed to get settings for server {guild_id}")
            await self.send_embed(message, utils.error_embed("Error", "Failed to get server settings."))
            return

        if action == 'status':
            logger.debug("Showing random response status")
            await self.send_embed(message, utils.create_embed(
                "Random Response Settings",
                None,
                [
                    {'name': 'Status', 'value': "Enabled" if settings['random_responses_enabled'] else "Disabled", 'inline': True},
                    {'name': 'Chance', 'value': f"{settings['random_response_chance']}%", 'inline': True}
                ]
            ))

        elif action == 'on':
            logger.debug("Enabling random responses")
            if database.set_random_responses(guild_id, True):
                logger.info("Random responses enabled")
                await self.send_embed(message, utils.create_embed("Random Responses Enabled"))
            else:
                logger.error("Failed to enable random responses")
                await self.send_embed(message, utils.error_embed("Error", "Failed to enable random responses."))

        elif action == 'off':
            logger.debug("Disabling random responses")
            if database.set_random_responses(guild_id, False):
                logger.info("Random responses disabled")
                await self.send_embed(message, utils.create_embed("Random Responses Disabled"))
            else:
                logger.error("Failed to disable random responses")
                await self.send_embed(message, utils.error_embed("Error", "Failed to disable random responses."))

        elif action == 'chance' and len(parts) > 1 and parts[1].isdigit():
            chance = int(parts[1])
            logger.debug(f"Setting random chance to {chance}%")
            if not 1 <= chance <= 100:
                await self.send_embed(message, utils.create_help_embed(
                    "Invalid Chance",
                    "Chance must be between 1 and 100.",
                    ["!random chance 20"]
                ))
                return

            if database.set_random_chance(guild_id, chance):
                logger.info(f"Random chance set to {chance}%")
                await self.send_embed(message, utils.create_embed(
                    "Random Chance Updated",
                    f"Random response chance set to {chance}%."
                ))
            else:
                logger.error("Failed to update random chance")
                await self.send_embed(message, utils.error_embed("Error", "Failed to update random chance."))

        else:
            logger.debug("Invalid random command action")
            await self.send_embed(message, utils.create_help_embed(
                "Random Responses",
                "Manage random response settings",
                ["!random status", "!random on", "!random off", "!random chance 20"]
            ))

    async def on_message(self, message):
        logger.debug(f"Fluxer message received - Channel: {message.channel_id}, Author: {message.author.id}")

        # Skip bot messages first
        if message.author.bot:
            logger.debug("Skipping bot message")
            return

        # DM channels aren't cached so fetch them
        if message.channel is None:
            message._channel = await self.fetch_channel(message.channel_id)
        guild_id = message.channel.guild_id

        # Handle commands
        if message.content.startswith(config.COMMAND_PREFIX):
            logger.info(f"Processing command: {message.content}")
            parts = message.content[len(config.COMMAND_PREFIX):].split(maxsplit=1)
            if parts and parts[0] in self.commands:
                args = parts[1] if len(parts) > 1 else ""
                try:
                    await self.commands[parts[0]](message, guild_id, args)
                except Exception as e:
                    logger.error(f"Unhandled command error in {parts[0]}: {e}", exc_info=True)
                    await self.send_embed(message, utils.error_embed("Error", "An unexpected error occurred."))
            return

        if guild_id is None:
            logger.debug("Message is in DM, should respond")
            system_prompt = database.get_dm_prompt(message.author.id)
        else:
            logger.debug("Checking if should respond to server message")
            settings = database.get_server_settings(guild_id)
            if not settings:
                logger.warning(f"No settings found for server {guild_id}")
                return
            mentioned = self.user in message.mentions
            replied_to_bot = message.referenced_message is not None and message.referenced_message.author == self.user
            if not utils.should_respond(message.content, mentioned, replied_to_bot, settings):
                logger.debug("Decided not to respond to message")
                return
            system_prompt = settings['system_prompt']

        content = clean_content(message).strip()
        logger.info(f"Preparing response to message: {content[:50]}...")
        try:
            await message.channel.trigger_typing()
            users = [message.author] + message.mentions
            context = [{'role': 'system', 'content': system_prompt}]

            logger.debug(f"Getting message history (max {config.MAX_CONTEXT_MESSAGES} messages)")
            history_data = await self._http.get_messages(
                message.channel_id,
                limit=config.MAX_CONTEXT_MESSAGES,
                before=message.id
            )
            history = [fluxer.Message.from_data(data) for data in history_data]
            history.sort(key=attrgetter('id'))
            history_ids = set()
            for hist_msg in history:
                if hist_msg.author.bot and hist_msg.author != self.user:
                    continue
                history_ids.add(hist_msg.id)
                users.append(hist_msg.author)
                context.append({
                    'role': 'user' if hist_msg.author != self.user else 'assistant',
                    'content': clean_content(hist_msg)
                })

            # Add replied message only if it wasn't already captured in history
            replied_msg = message.referenced_message
            if replied_msg and replied_msg.id not in history_ids:
                logger.debug("Adding replied message to context (outside history window)")
                users.append(replied_msg.author)
                context.append({
                    'role': 'user' if replied_msg.author != self.user else 'assistant',
                    'content': clean_content(replied_msg)
                })

            context.append({'role': 'user', 'content': content})

            try:
                logger.debug(f"Getting response from Ollama using model {config.MODEL_NAME}")
                response = await utils.get_ollama_response(context, config.MODEL_NAME)
                response_content = utils.add_mentions(response.message.content, users)
                logger.info("Successfully got response from Ollama")
                logger.debug(f"Response content: {response_content[:100]}...")
                await utils.split_and_send_message(message, response_content)
            except asyncio.TimeoutError:
                logger.error("Ollama response timed out")
                await message.reply("My response timed out. Try again later.")
            except Exception as e:
                logger.error(f"Error getting response from Ollama: {e}", exc_info=True)
                await message.reply("Something went wrong while generating a response.")

        except Exception as e:
            logger.error(f"Error in message processing: {e}", exc_info=True)
            await message.reply("Something went wrong while processing your message.")
