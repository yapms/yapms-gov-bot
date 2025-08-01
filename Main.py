
import discord
from discord import File, Interaction, app_commands
from discord.app_commands.commands import autocomplete
from discord.ext import commands
from dotenv import load_dotenv
import os
import json

load_dotenv()
token = os.getenv('DISCORD_TOKEN')

bot = commands.Bot(command_prefix="!", intents = discord.Intents.all())
@bot.event
async def on_ready():
    print("Bot is up and running")
    try:
        synced = await bot.tree.sync()
        print(f"synced {len(synced)} command(s)")
    except Exception as e:
        print(e)

async def get_voter_data(arg):
    with open("registered_voters.json") as f:
        data = json.load(f)
        if arg != "":
            for i in data:
                if i["user"] == arg:
                    return i
        else:
            return data

async def set_voter_data(arg, new_data):
    with open("registered_voters.json") as f:
        data = json.load(f)
        with open("registered_voters.json", "w+") as f:
            if arg != "":
                for i in range(len(data)):
                    item = data[i]
                    if item["user"] == arg:
                        data[i] = new_data
                        json.dump(data, f)
                        return
            else:
                data = new_data
                json.dump(data, f)
                return

async def get_party_data(arg):
    with open("parties.json") as f:
        data = json.load(f)
        if arg != "":
            for i in data:
                if i["name"].lower() == arg.lower():
                    return i
        else:
            return data

async def set_party_data(arg, new_data):
    with open("parties.json") as f:
        data = json.load(f)
        with open("parties.json", "w+") as f:
            if arg != "":
                for i in range(len(data)):
                    item = data[i]
                    if item["name"].lower() == arg.lower():
                        data[i] = new_data
                        json.dump(data, f)
                        return
            else:
                data = new_data
                json.dump(data, f)
                return

async def get_ballot_data():
    with open("casted_votes.json") as f:
        data = json.load(f)
        return data

async def set_ballot_data(new_data):
    with open("casted_votes.json") as f:
        data = json.load(f)
        with open("casted_votes.json", "w+") as f:
            data = new_data
            json.dump(data, f)
            return

async def get_party_names(
    interaction: discord.Interaction, 
    current:str,
) -> app_commands.Choice[str]:
    with open("parties.json") as f:
        data = json.load(f)
        array = []
        for i in range(len(data)):
            item = data[i]["name"]
            if len(current) > 0:
                if item.lower().startswith(current.lower()):
                    array.append(item)
            else:
                array.append(item)
    return [app_commands.Choice(name = i, value = i)
            for i in array if current.lower() in i.lower()]

@bot.tree.command(name="register", description="Register to vote to join a party or participate in server elections")
async def get_registered_voter_role(ctx):
    user = ctx.user
    voter_data = await get_voter_data("")
    if user.id in voter_data:
        await ctx.response.send_message("You are already registered.", ephemeral = True)
    else:
        role = discord.utils.get(ctx.guild.roles, name="Registered Voter")
        await user.add_roles(role)
        new_registered_voter = {"user":user.id, "party":""}
        voter_data.append(new_registered_voter)
        await set_voter_data("", voter_data)
        await ctx.response.send_message("You are now a registered voter! Type '/partyinfo' to see a list of the parties you could join, or use /createparty to create your own.", ephemeral = True)


@bot.tree.command(name="partyinfo", description="Load information about a specific party")
async def party_commands(ctx, party_name: str = ""):
    if party_name == "":
        party_data = await get_party_data("")
        embed = discord.Embed()
        field_value = ""
        for i in range(len(party_data)):
            item = str(party_data[i]["name"])
            field_value = field_value+"\n "+item
        embed.add_field(name = "Parties", value = field_value, inline = False)
        await ctx.response.send_message(embed = embed, ephemeral = True)
    else:
        party_data = await get_party_data(party_name)
        if party_data != None:
            embed = discord.Embed()
            #file = discord.File
            #if party_data["logo_path"] != "":
            #    file = discord.File(f"party_logos\\{party_data["name"]}.png", filename=f"{party_data["name"]}.png")
            #embed.set_thumbnail(url="attachment://thumbnail.png")
            embed.set_image(url=f"attachment://{party_data["name"]}.png")
            embed.add_field(name = "Party Name", value = party_data["name"], inline = False)
            embed.add_field(name = "Party Slogan", value = party_data["slogan"], inline = False)
            embed.add_field(name = "Party Leader", value = f"<@{party_data["party_leader"]}>", inline = False)
            field_value = ""
            for i in range(len(party_data["party_members"])):
                item = str(party_data["party_members"][i])
                field_value = field_value+"\n <@"+item+">"
            embed.add_field(name = "Party Members", value = field_value, inline = False)
            await ctx.response.send_message(embed = embed, ephemeral = True)
        else:
            await ctx.response.send_message("Party does not exist!", ephemeral = True)


@bot.tree.command(name="createparty", description="Create a new party")
async def party_commands(ctx, new_party: str = ""):
    voter_data = await get_voter_data(ctx.user.id)
    new_party = new_party.strip()
    if voter_data["party"] == "":
        party_data = await get_party_data("")
        for party in party_data:
            if party["name"].lower() == new_party.lower():
                await ctx.response.send_message(f"{party["name"]} already exists!")
                return
        #for loop did not find any duplicate parties, proceeding with creating party
        role = discord.utils.get(ctx.guild.roles, name="Party Leader")
        await ctx.user.add_roles(role)
        voter_data["party"] = new_party
        new_party_dict = {"name":new_party, "slogan": "", "logo_path": "", "party_leader":ctx.user.id, "party_members":[ctx.user.id]}
        party_data.append(new_party_dict)
        await set_voter_data(voter_data["user"], voter_data)
        await set_party_data("", party_data)
        await ctx.response.send_message(f"<@{voter_data["user"]}> has created the {new_party} Party!")
    else:
        await ctx.response.send_message(f"You are a member of the {voter_data["party"]} Party, you cannot create a new party.", ephemeral = True)

@bot.tree.command(name="leaveparty", description="Leave your current party")
async def party_commands(ctx):
        voter_data = await get_voter_data(ctx.user.id)
        if voter_data["party"] == "":
            await ctx.response.send_message("You are not in a party.", ephemeral = True)
            return
        else:
            if len(party_data["party_members"]) > 1:
                if party_data["party_leader"] == ctx.user.id:
                    await ctx.response.send_message("You are the party's leader - you must /resign before you can leave.", ephemeral = True)
                    return
                else:
                    party_data["party_members"].remove(ctx.user.id)
                    voter_data["party"] = ""
                    role = discord.utils.get(ctx.guild.roles, name="Party Leader")
                    await ctx.user.remove_roles(role)
                    await set_voter_data(voter_data["user"], voter_data)
                    await set_party_data(party_data["name"], party_data)
                    await ctx.response.send_message(f"<@{voter_data["user"]}> has left the {party_data["name"]} Party.")
            else:
                party_name = party_data["name"]
                party_data = await get_party_data("")
                for i in range(len(party_data)):
                    item = party_data[i]
                    if item["name"] == party_name:
                        party_data.pop(i)
                        break
                voter_data["party"] = ""
                await set_voter_data(voter_data["user"], voter_data)
                await set_party_data("", party_data)
                await ctx.response.send_message(f"<@{voter_data["user"]}> has left the {party_name} Party.")


@bot.tree.command(name="joinparty", description="Join an existing party")
@app_commands.describe(party_name = 'The party you would like to join')
@app_commands.autocomplete(party_name = get_party_names)
async def party_commands(ctx, party_name : str = ""):
    voter_data = await get_voter_data(ctx.user.id)
    if voter_data["party"] != "":
        await ctx.response.send_message(f"You already belong to the {voter_data["party"]} Party.", ephemeral = True)
        return
    party = party_name.strip()
    if party == "":
        await ctx.response.send_message("here are the parties you could join")
    else:
        party_data = await get_party_data(party)
        party_data["party_members"].append(ctx.user.id)
        voter_data["party"] = party
        await set_party_data(party, party_data)
        await set_voter_data(ctx.user.id, voter_data)
        await ctx.response.send_message(f"<@{ctx.user.id}> has joined the {party_data["name"]} Party.")


@bot.tree.command(name="partyslogan", description="View or edit your party's slogan")
async def party_commands(ctx, new_slogan : str = ""):
    voter_data = await get_voter_data(ctx.user.id)
    party_data = await get_party_data(voter_data["party"])
    if party_data == None:
        await ctx.response.send_message("You are not in a party.", ephemeral = True)
        return
    else:
        new_slogan = new_slogan.strip()
        if new_slogan == "":
            await ctx.response.send_message(f"The {party_data["name"]} Party - {party_data["slogan"]}", ephemeral = True)
        else:
            if party_data["party_leader"] == voter_data["user"]:
                party_data["slogan"] = new_slogan
                await set_party_data(party_data["name"], party_data)
                await ctx.response.send_message("Party slogan updated.", ephemeral = True)
            else:
                await ctx.response.send_message("You are not the party's leader, you cannot edit the slogan.", ephemeral = True)


@bot.tree.command(name="partylogo", description="View or edit your party's logo")
async def party_commands(ctx, new_logo : discord.Attachment):
    voter_data = await get_voter_data(ctx.user.id)
    party_data = await get_party_data(voter_data["party"])
    if party_data == None:
        await ctx.response.send_message("You are not in a party.", ephemeral = True)
        return
    else:
        if party_data["party_leader"] == voter_data["user"]:           
            new_logo.filename = f"{party_data["name"]}.png"
            party_data["logo"] = new_logo.filename
            await new_logo.save(f"party_logos\\{new_logo.filename}")
            await set_party_data(party_data["name"], party_data)
            await ctx.response.send_message("Party logo updated.", ephemeral = True)
        else:
            await ctx.response.send_message("You are not the party's leader, you cannot edit the logo.", ephemeral = True)


@bot.tree.command(name="partykick", description="Kick a member from your party")
async def party_commands(ctx, party_member : discord.Member):
    party_leader = ctx.user.id
    party_leader_data = await get_voter_data(party_leader)
    party_data = await get_party_data(party_leader_data["party"])
    if party_data["party_leader"] == ctx.user.id:
        if party_member.id in party_data["party_members"]:
            party_data["party_members"].remove(party_member.id)
            kicked_member_data = await get_voter_data(party_member.id)
            kicked_member_data["party"] = ""
            await set_voter_data(party_member.id, kicked_member_data)
            await set_party_data(party_data["name"], party_data)
            await ctx.response.send_message(f"<@{party_member.id}> has been kicked from the {party_data["name"]} Party.")
        else:
            await ctx.response.send_message(f"This user is not a member of the {party_data["name"]} Party.", ephemeral = True)
    else:
        await ctx.response.send_message("You are not the party's leader, you cannot kick party members.", ephemeral = True)

@bot.tree.command(name="resign", description="Resign from the leadership of your party.")
async def party_commands(ctx, new_leader : discord.Member):
    former_leader = ctx.user.id
    former_leader_data = await get_voter_data(former_leader)
    party_data = await get_party_data(former_leader_data["party"])
    if party_data["party_leader"] != former_leader:
        await ctx.response.send_message(f"You are not the leader of the {party_data["name"]} Party.", ephemeral = True)
        return
    else:
        if new_leader.id in party_data["party_members"]:
            role = discord.utils.get(ctx.guild.roles, name="Party Leader")
            await new_leader.add_roles(role)
            await ctx.user.remove_roles(role)
            party_data["party_leader"] = new_leader.id
            await set_party_data(party_data["name"], party_data)
            await ctx.response.send_message(f"<@{former_leader}> has stepped down from being the leader of the {former_leader_data["party"]} Party. <@{party_data["party_leader"]}> has become the new leader!")
        else:
            await ctx.response.send_message(f"This user is not a member of the {former_leader_data["party"]} Party.", ephemeral = True)
            return


@bot.tree.command(name="startelection", description="Starts an election to select a new president.")
async def start_election(ctx):
    if ctx.user.guild_permissions.administrator == True:
        is_election = True
        role = discord.utils.get(ctx.guild.roles, name="Registered Voter")
        await ctx.response.send_message(f"Attention all <@&{role.id}>'s, an election is underway! Be sure to vote for your preferred candidate using /vote. All eligible party leaders up for vote should be visible as an option.")  

@bot.tree.command(name="vote", description="Vote in the election.")
async def vote(ctx, new_president : discord.Member):
    roles = ctx.user.roles
    role = discord.utils.get(ctx.guild.roles, name="Registered Voter")
    if role in roles:
        ballot_data = await get_ballot_data()
        for i in ballot_data:
            for i in range(len(ballot_data)):
                ballot = ballot_data[i]
                if ballot["voter"] == ctx.user.id:
                    if new_president.id == ballot["president"]:
                        await ctx.response.send_message(f"You have already cast your vote for <@{new_president.id}>.", ephemeral = True)
                        return
                    else:
                        prev_vote = ballot["president"]
                        ballot["president"] = new_president.id
                        await set_ballot_data(ballot_data)
                        await ctx.response.send_message(f"You have withdrawn your vote for <@{prev_vote}> and instead cast your vote for <@{new_president.id}>!", ephemeral = True)
                        return
        #voter has not yet submit their vote, continuing with adding their vote
        vote = {"voter":ctx.user.id, "president":new_president.id}
        ballot_data.append(vote)
        await set_ballot_data(ballot_data)
        await ctx.response.send_message(f"You have cast your vote for <@{new_president.id}>!", ephemeral = True)
    else:
        await ctx.response.send_message("You are not a registered voter! Use the command /register to become a registered voter.", ephemeral = True)
        
@bot.tree.command(name="endelection", description="Ends the currently running election.")
async def end_election(ctx):
    if ctx.user.guild_permissions.administrator == True:
        is_election = False
        role = discord.utils.get(ctx.guild.roles, name="Registered Voter")
        #await ctx.response.send_message(f"Attention all <@&{role.id}>'s, the election is now over! The results will be announced soon.")
        ballot_data = await get_ballot_data()
        tally_array = []
        for i in range(len(ballot_data)):
            new_entry = True
            ballot = ballot_data[i]
            #checks for existing counts
            for j in tally_array:
                if j["president"] == ballot["president"]:
                    j["count"] += 1
                    new_entry = False
                    break
            #ballot not in array if new_entry is still true
            if new_entry == True:
                new_count = {"president":ballot["president"], "count": 1}
                tally_array.append(new_count)
        #calculation is complete
        largest_count = 0
        leading_candidates = []
        for i in range(len(tally_array)):
            candidate = tally_array[i]
            if candidate["count"] > largest_count:
                largest_count = candidate["count"]
                leading_candidates.clear()
                leading_candidates.append(candidate)
            elif candidate["count"] == largest_count:
                leading_candidates.append(candidate)
        if len(leading_candidates) > 1:
            await ctx.response.send_message(f"Attention all <@&{role.id}>'s, the results have been tallied! There has been a {len(leading_candidates)}-way tie!")
        elif len(leading_candidates) == 1:
            await ctx.response.send_message(f"Attention all <@&{role.id}>'s, the results have been tallied! The candidate who received the majority of votes and is the next president goes to <@{leading_candidates[0]["president"]}>!")
bot.run(token)
