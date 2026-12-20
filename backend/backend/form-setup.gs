/**
 * RoadGuard - public pothole report form + response sheet
 *
 * HOW TO USE (takes about 2 minutes):
 * 1. Open https://script.google.com while signed in to your Google account.
 * 2. Click "New project", delete the sample code, and paste ALL of this file.
 * 3. Click the Save icon, then click "Run" (function: createPotholeForm).
 * 4. Google asks for permission the first time: click "Review permissions",
 *    choose your account, then "Advanced" -> "Go to project" -> "Allow".
 *    (This only lets the script create a Form and a Sheet in YOUR Drive.)
 * 5. Open "Execution log" at the bottom: it shows 3 links
 *    - the form to SHARE with people,
 *    - the form EDITOR (to add the photo question, see step 6),
 *    - the response SPREADSHEET where all answers arrive.
 * 6. Google does not let scripts create photo-upload questions, so add it by hand:
 *    Open the editor link -> click "+" (Add question) -> type
 *    "Photo of the pothole" -> change type to "File upload" -> Continue ->
 *    turn on "Allow only specific file types" -> tick "Image" ->
 *    Maximum number of files: 3 -> Maximum file size: 10 MB -> turn on "Required"
 *    -> drag the question to the top (just under the title).
 *    Note: people must be signed in to a Google account to upload a photo.
 */

function createPotholeForm() {
  var form = FormApp.create('Report a Pothole - RoadGuard');

  form.setDescription(
    'Help make roads safer for two-wheeler riders!\n\n' +
    'We are a student team building RoadGuard for a Road Safety Hackathon. ' +
    'It warns riders about potholes and broken roads before they reach them. ' +
    'Please report any pothole near your home, college or daily route, in a city or a village.\n\n' +
    'Takes 1 minute: a photo, the location, and a few quick details.\n\n' +
    'SAFETY FIRST: never stop in traffic or ride while taking a photo. ' +
    'Only take photos when you are safely off the road.'
  );
  form.setProgressBar(false);
  form.setAllowResponseEdits(false);
  form.setLimitOneResponsePerUser(false);
  form.setConfirmationMessage(
    'Thank you! Your report helps protect riders on this road. ' +
    'Saw another pothole? Submit the form again.'
  );

  // Location
  form.addSectionHeaderItem()
    .setTitle('Where is the pothole?');

  form.addTextItem()
    .setTitle('Google Maps link or coordinates of the pothole')
    .setHelpText(
      'Open Google Maps, long-press exactly on the pothole spot, then copy the coordinates ' +
      '(for example 26.8467, 80.9462) or tap Share and copy the link. Paste it here.'
    )
    .setRequired(true);

  form.addTextItem()
    .setTitle('Road name or nearest landmark')
    .setHelpText('For example: "MG Road, near City Hospital gate"')
    .setRequired(true);

  form.addTextItem()
    .setTitle('City, town or village')
    .setRequired(true);

  form.addTextItem()
    .setTitle('District and State')
    .setRequired(false);

  form.addMultipleChoiceItem()
    .setTitle('What kind of road is it?')
    .setChoiceValues([
      'City road',
      'Village road',
      'District road',
      'State or National Highway',
      'Not sure'
    ])
    .setRequired(true);

  // About the pothole
  form.addSectionHeaderItem()
    .setTitle('About the pothole');

  form.addMultipleChoiceItem()
    .setTitle('How big is it?')
    .setChoiceValues([
      'Small (fist-sized)',
      'Medium (plate-sized)',
      'Large (bucket-sized or bigger)',
      'Broken road stretch (many potholes together)'
    ])
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('How deep is it?')
    .setChoiceValues([
      'Shallow (a small bump)',
      'Medium (a strong jolt)',
      'Deep (a wheel can sink in)',
      'Not sure'
    ])
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('Where is it on the road? (facing the direction of traffic)')
    .setChoiceValues([
      'Left side',
      'Centre',
      'Right side',
      'Across the full width',
      'Not sure'
    ])
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('Is it filled with water right now?')
    .setChoiceValues(['Yes', 'No', 'Not sure'])
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('Is the road lit at night here?')
    .setChoiceValues(['Yes, well lit', 'Poorly lit', 'No street lights', 'Not sure'])
    .setRequired(false);

  form.addMultipleChoiceItem()
    .setTitle('Since when has this pothole been there?')
    .setChoiceValues([
      'Appeared recently (this week)',
      'A few weeks',
      'A few months or longer',
      'It was repaired but came back',
      'Not sure'
    ])
    .setRequired(false);

  // Safety experience
  form.addSectionHeaderItem()
    .setTitle('Your experience');

  form.addMultipleChoiceItem()
    .setTitle('Have you seen a fall, accident or near-miss at this pothole?')
    .setChoiceValues([
      'Yes, an accident or fall',
      'Yes, a near-miss (sudden brake or swerve)',
      'No',
      'Not sure'
    ])
    .setRequired(false);

  form.addMultipleChoiceItem()
    .setTitle('Do you ride a two-wheeler?')
    .setChoiceValues(['Yes, daily', 'Sometimes', 'No'])
    .setRequired(false);

  form.addParagraphTextItem()
    .setTitle('Anything else we should know? (optional)')
    .setRequired(false);

  // Consent
  form.addCheckboxItem()
    .setTitle('Consent')
    .setChoiceValues([
      'I agree that the RoadGuard team may use this report (photo and location) for research ' +
      'and the road safety hackathon. No personal details are shared.'
    ])
    .setRequired(true);

  // Linked response spreadsheet
  var ss = SpreadsheetApp.create('RoadGuard - Pothole Reports (responses)');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());

  // Team tab for tracking each report (verification status etc.)
  var team = ss.insertSheet('Team review');
  team.getRange(1, 1, 1, 6).setValues([[
    'Report row #', 'Latitude', 'Longitude', 'Verified? (Yes/No/Duplicate)', 'Severity (1-3)', 'Team notes'
  ]]).setFontWeight('bold');
  team.setFrozenRows(1);

  Logger.log('SHARE this form link with people:  ' + form.getPublishedUrl());
  Logger.log('EDIT the form (add the photo question): ' + form.getEditUrl());
  Logger.log('RESPONSES spreadsheet: ' + ss.getUrl());
}
