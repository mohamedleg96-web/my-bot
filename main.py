import discord
from discord.ext import commands
import asyncio
from flask import Flask
from threading import Thread
import os

# --- جزء الـ Keep Alive لإبقاء البوت مستيقظاً 24 ساعة ---
app = Flask('')

@app.route('/')
def home():
    return "البوت شغال بنجاح!"

def run():
    # تم التعديل هنا ليناسب Railway
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()
# --------------------------------------------------

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# آيدي الروم الخاص بك
LOG_CHANNEL_ID = 1474091105657295112  

# 1. كلاس أزرار القبول والرفض
class AdminDecisionView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="قبول", style=discord.ButtonStyle.success, custom_id="approve_vacation")
    async def approve_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = interaction.message.embeds[0]
        user_id = int(embed.footer.text.replace("ID: ", ""))
        member = interaction.guild.get_member(user_id)
        
        if member:
            try:
                await member.send(f"✅ مرحباً {member.mention}، تم **قبول** طلب الإجازة الخاص بك من قبل الإدارة.")
            except discord.Forbidden:
                pass
        
        embed.color = discord.Color.green()
        embed.title = "✅ طلب إجازة (مقبول)"
        for child in self.children: child.disabled = True
            
        await interaction.response.edit_message(embed=embed, view=self)
        await interaction.followup.send(f"🟢 تم قبول طلب العضو بواسطة {interaction.user.mention}", ephemeral=True)

    @discord.ui.button(label="رفض", style=discord.ButtonStyle.danger, custom_id="deny_vacation")
    async def deny_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = interaction.message.embeds[0]
        user_id = int(embed.footer.text.replace("ID: ", ""))
        member = interaction.guild.get_member(user_id)
        
        if member:
            try:
                await member.send(f"❌ مرحباً {member.mention}، للأسف تم **رفض** طلب الإجازة الخاص بك من قبل الإدارة.")
            except discord.Forbidden:
                pass
        
        embed.color = discord.Color.red()
        embed.title = "❌ طلب إجازة (مرفوض)"
        for child in self.children: child.disabled = True
            
        await interaction.response.edit_message(embed=embed, view=self)
        await interaction.followup.send(f"🔴 تم رفض طلب العضو بواسطة {interaction.user.mention}", ephemeral=True)

# 2. كلاس زر التقديم الأساسي
class VacationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="تقديم طلب إجازة", style=discord.ButtonStyle.blurple, custom_id="apply_vacation")
    async def apply_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("🔹 تم بدء طلب الإجازة، يرجى التحقق من الرسائل الخاصة (DMs) لإكمال البيانات.", ephemeral=True)
        user = interaction.user
        try:
            async def ask_question(question_text):
                await user.send(f"📝 **{question_text}**\n*(⏱️ لديك 10 دقائق للإجابة، أو أرسل `0` للإلغاء)*")
                def check(m): return m.author == user and isinstance(m.channel, discord.DMChannel)
                msg = await bot.wait_for('message', check=check, timeout=600.0)
                return msg.content
            
            name = await ask_question("ما هو اسمك؟")
            if name == "0": return await user.send("❌ تم الإلغاء.")
            reason = await ask_question("ما هو سبب الإجازة؟")
            if reason == "0": return await user.send("❌ تم الإلغاء.")
            duration = await ask_question("ما هي مدة الإجازة؟")
            if duration == "0": return await user.send("❌ تم الإلغاء.")
            role = await ask_question("ما هو اسم الرتبة الحالية الخاصة بك؟")
            if role == "0": return await user.send("❌ تم الإلغاء.")
            
            await user.send("✅ **تم التقديم بنجاح!**")
            log_channel = bot.get_channel(LOG_CHANNEL_ID)
            if log_channel:
                log_embed = discord.Embed(title="✈️ طلب إجازة جديد", color=discord.Color.orange())
                log_embed.add_field(name="الاسم:", value=name, inline=False)
                log_embed.add_field(name="الرتبة:", value=role, inline=False)
                log_embed.add_field(name="المدة:", value=duration, inline=False)
                log_embed.add_field(name="السبب:", value=reason, inline=False)
                log_embed.set_footer(text=f"ID: {user.id}")
                await log_channel.send(embed=log_embed, view=AdminDecisionView())
        except asyncio.TimeoutError:
            await user.send("⏱️ انتهى الوقت، تم إلغاء الطلب.")
        except discord.Forbidden:
            pass

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name}")
    bot.add_view(VacationView())
    bot.add_view(AdminDecisionView())

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_vacation(ctx):
    embed = discord.Embed(title="═══ بَوَّابَةُ تَقْدِيمِ الإِجَازَاتِ ═══", color=discord.Color.dark_gold())
    await ctx.send(embed=embed, view=VacationView())

keep_alive()
bot.run(os.environ.get('TOKEN'))
